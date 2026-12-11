"""Mac relay for Phase P1.

The Mac handles transient pairing and the encrypted control channel, then
forwards plaintext requests to the MIB receiver and encrypts its responses.
It also forwards TCP and UDP media ports discovered in binary SETUP plists.
Raw traffic is written only to the caller-provided private output directory.
"""
import plistlib
import re
import select
import socket
import threading
import time
from pathlib import Path

import ap_pair

PORT_KEY = re.compile(r"port$", re.I)


# ---------------------------------------------------------------- Nachrichten


def split_message(data):
    """Extract a complete HTTP/RTSP message as (head, body, rest), or None."""
    return ap_pair.split_request(data)


def plist_of(head, body):
    if not body or not body.startswith(b"bplist00"):
        return None
    try:
        return plistlib.loads(body)
    except Exception:
        return None


def find_ports(obj, out=None, path=""):
    """Find integer-valued keys ending in Port recursively, as {path: port}."""
    out = {} if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}/{k}"
            if isinstance(v, int) and not isinstance(v, bool) and PORT_KEY.search(str(k)) and 0 < v < 65536:
                out[p] = v
            else:
                find_ports(v, out, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            find_ports(v, out, f"{path}[{i}]")
    return out


def keys_of(obj, depth=0):
    """Summarize plist keys without values for the console."""
    if isinstance(obj, dict):
        parts = []
        for k, v in obj.items():
            sub = keys_of(v, depth + 1) if depth < 2 else ""
            parts.append(f"{k}{sub}")
        return "{" + ", ".join(parts) + "}"
    if isinstance(obj, list) and obj:
        return "[" + keys_of(obj[0], depth + 1) + (f", …{len(obj)}" if len(obj) > 1 else "") + "]"
    return ""


class MessageLog:
    """Parse and log messages from one direction of a byte stream."""

    def __init__(self, session, direction):
        self.s, self.dir, self.buf, self.n = session, direction, b"", 0

    def feed(self, data):
        self.buf += data
        while True:
            m = split_message(self.buf)
            if not m:
                if len(self.buf) > 1 << 20:  # HTTP no longer recognizable
                    self.s.report("error", f"{self.dir}: no HTTP detected; recording paused", b"")
                    self.buf = b""
                return
            head, body, self.buf = m
            self.n += 1
            self.s.message(self.dir, self.n, head, body)


# ---------------------------------------------------------------- Forwarders


class Forwarders:
    """Forward discovered TCP and UDP ports without changing their payloads.
    A Mac-side listener maps traffic in each direction to the corresponding
    endpoint and port; the last observed UDP peer is remembered."""

    def __init__(self, session, mib_ip, iphone_addr, offset=0):
        self.s = session
        self.offset = offset  # host-test offset avoids binding the same port twice
        self.mib_ip = mib_ip
        host = str(iphone_addr[0])
        # use IPv6 dual-stack addresses, mapping IPv4 peers
        self.iphone = tuple(iphone_addr) if ":" in host else ("::ffff:" + host, iphone_addr[1], 0, 0)
        self.ports = {}
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.stats = {}

    def _iphone_to(self, port):
        a = list(self.iphone)
        a[1] = port
        return tuple(a)

    def add(self, port, why):
        with self.lock:
            if port in self.ports:
                return
            self.ports[port] = why
        for kind, fn in (("udp", self._udp), ("tcp", self._tcp)):
            try:
                sock = self._bind(kind, port)
            except OSError as e:
                self.s.report("error", f"Port {port}/{kind} ({why}) unavailable: {e}", b"")
                continue
            self.s.report("port", f"forward {port}/{kind} weiter ({why})", b"")
            threading.Thread(target=fn, args=(sock, port), daemon=True).start()

    def _bind(self, kind, port):
        typ = socket.SOCK_DGRAM if kind == "udp" else socket.SOCK_STREAM
        s = socket.socket(socket.AF_INET6, typ)
        s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("::", port + self.offset))
        if kind == "tcp":
            s.listen(4)
        return s

    def _count(self, key, n):
        with self.lock:
            c = self.stats.setdefault(key, [0, 0])
            c[0] += 1
            c[1] += n

    def _udp(self, sock, port):
        to_mib = ("::ffff:" + self.mib_ip, port)
        to_iphone = self._iphone_to(port)
        while not self.stop.is_set():
            r, _, _ = select.select([sock], [], [], 0.5)
            if not r:
                continue
            try:
                data, src = sock.recvfrom(65536)
            except OSError:
                continue
            if src[0].removeprefix("::ffff:") == self.mib_ip:
                to_mib = src
                self._count(f"udp {port} MIB→iPhone", len(data))
                dest = to_iphone
            else:
                to_iphone = src
                self._count(f"udp {port} iPhone→MIB", len(data))
                dest = to_mib
            try:
                sock.sendto(data, dest)
            except OSError as e:
                self.s.report("error", f"udp {port} an {dest[0]}: {e}", b"")
        sock.close()

    def _tcp(self, listener, port):
        while not self.stop.is_set():
            r, _, _ = select.select([listener], [], [], 0.5)
            if not r:
                continue
            conn, src = listener.accept()
            ip = src[0].removeprefix("::ffff:")
            if ip == self.mib_ip:
                target, name = self._iphone_to(port), f"tcp {port} MIB→iPhone"
                fam = socket.AF_INET6 if ":" in str(target[0]) else socket.AF_INET
            else:
                target, name = (self.mib_ip, port), f"tcp {port} iPhone→MIB"
                fam = socket.AF_INET
            try:
                up = socket.socket(fam, socket.SOCK_STREAM)
                up.settimeout(5)
                up.connect(target)
                up.settimeout(None)
            except OSError as e:
                self.s.report("error", f"{name}: destination connection failed: {e}", b"")
                conn.close()
                continue
            self.s.report("port", f"{name}: connection accepted and relayed", b"")
            threading.Thread(target=self._pipe, args=(conn, up, name), daemon=True).start()
        listener.close()

    def _pipe(self, a, b, name):
        first = {a: True, b: True}
        back = name.replace("MIB→iPhone", "X").replace("iPhone→MIB", "MIB→iPhone").replace("X", "iPhone→MIB")
        socks = [a, b]
        while socks and not self.stop.is_set():
            r, _, _ = select.select(socks, [], [], 0.5)
            for s in r:
                try:
                    data = s.recv(65536)
                except OSError:
                    data = b""
                other = b if s is a else a
                if not data:
                    try:
                        other.shutdown(socket.SHUT_WR)
                    except OSError:
                        pass
                    socks.remove(s)
                    continue
                label = name if s is a else back
                if first[s]:
                    first[s] = False
                    self.s.raw(label.replace(" ", "-").replace("→", "-to-"), data[:4096])
                self._count(label, len(data))
                try:
                    other.sendall(data)
                except OSError:
                    socks = []
        a.close()
        b.close()


# ---------------------------------------------------------------- Session


class ProxySession:
    """Handle one iPhone connection to the test receiver."""

    def __init__(self, conn, peer, mib, outdir, report, conn_no=1, forwarders=None, info_hook=None):
        self.conn, self.peer, self.mib = conn, peer, mib
        self.out = Path(outdir)
        self.report_cb = report
        self.no = conn_no
        self.fw = forwarders
        self.info_hook = info_hook
        self.messages = []

    def report(self, kind, text, raw):
        self.report_cb(kind, f"[V{self.no}] {text}", raw)

    def raw(self, name, data):
        (self.out / f"connection{self.no}-{name}.bin").write_bytes(data)

    def message(self, direction, n, head, body):
        first = head.split("\r\n", 1)[0]
        ctype = re.search(r"(?im)^Content-Type: *(.*)$", head)
        extra = f", {ctype.group(1).strip()}" if ctype else ""
        extra += f", {len(body)} bytes" if body else ""
        tag = "up" if direction == "iPhone→MIB" else "down"
        name = f"connection{self.no}-{tag}{n:03d}"
        (self.out / f"{name}.bin").write_bytes(head.encode("latin1") + b"\r\n\r\n" + body)
        pl = plist_of(head, body)
        info = ""
        if pl is not None:
            (self.out / f"{name}.plist.txt").write_text(repr(pl))
            info = " " + keys_of(pl)
            ports = find_ports(pl)
            if ports:
                info += " Ports " + ", ".join(f"{k}={v}" for k, v in ports.items())
                if self.fw:
                    for k, v in ports.items():
                        self.fw.add(v, f"{direction} {k}")
        self.messages.append((direction, first))
        self.report("message", f"{direction}: {first}{extra}{info}", b"")

    def run(self, pair_wait_s=15.0, idle_s=120.0):
        conn = self.conn
        conn.settimeout(0.5)
        pairing = ap_pair.TransientPairing()
        cipher = None
        buf = b""
        end = time.time() + pair_wait_s
        # Phase 1: pair on the Mac or forward plaintext without pairing
        while time.time() < end:
            try:
                chunk = conn.recv(65536)
            except socket.timeout:
                continue
            except OSError as e:
                self.report("error", f"receive: {e}", b"")
                return
            if not chunk:
                self.report("end", "iPhone closed before relay", b"")
                return
            buf += chunk
            req = split_message(buf)
            if not req:
                if len(buf) >= 4 and not re.match(rb"^[A-Z]{3,8} ", buf):
                    self.report("error", "no initial HTTP/RTSP; forwarding raw bytes", b"")
                    self.raw("initial-raw", buf[:4096])
                    break
                continue
            head, body, rest = req
            first = head.split("\r\n", 1)[0]
            if " /pair-setup " not in first:
                self.report("plain", f"{first} (plaintext forwarded without pairing)", b"")
                break  # buffer remains intact and is forwarded to the MIB
            buf = rest
            self.raw(f"pair-{len(self.messages):02d}", head.encode("latin1") + b"\r\n\r\n" + body)
            answer, text = pairing.handle(body)
            conn.sendall(ap_pair.response(head, answer))
            self.messages.append(("iPhone→Mac", first))
            self.report("pair", text, b"")
            if pairing.secret:
                cipher = ap_pair.ControlCipher(pairing.secret)
                buf = cipher.feed(buf) if buf else b""
                break
            end = time.time() + pair_wait_s
        else:
            self.report("end", "no pairing within wait period", b"")
            return
        # Phase 2: connect to the MIB and relay
        try:
            mib = socket.create_connection(self.mib, timeout=5)
            mib.settimeout(None)
        except OSError as e:
            self.report("error", f"MIB receiver {self.mib[0]}:{self.mib[1]} unreachable: {e}", b"")
            return
        self.report("mib", f"connected to MIB receiver {self.mib[0]}:{self.mib[1]}"
                    f"{', encrypted channel' if cipher else ', plaintext'}", b"")
        up_log, down_log = MessageLog(self, "iPhone→MIB"), MessageLog(self, "MIB→iPhone")
        if buf:
            up_log.feed(buf)
            mib.sendall(buf)
        conn.settimeout(None)
        last = time.time()
        socks = [conn, mib]
        while socks:
            r, _, _ = select.select(socks, [], [], 1.0)
            if not r and time.time() - last > idle_s:
                self.report("end", f"{idle_s:.0f} s without traffic", b"")
                break
            for s in r:
                try:
                    data = s.recv(65536)
                except OSError:
                    data = b""
                if not data:
                    self.report("end", ("iPhone" if s is conn else "MIB") + " closed", b"")
                    socks = []
                    break
                last = time.time()
                if s is conn:
                    if cipher:
                        try:
                            data = cipher.feed(data)
                        except Exception:
                            self.report("error", "iPhone decryption failed", b"")
                            socks = []
                            break
                    if data:
                        up_log.feed(data)
                        mib.sendall(data)
                else:
                    down_log.feed(data)
                    if self.info_hook:
                        data = self.info_hook(data)
                    conn.sendall(cipher.encrypt(data) if cipher else data)
        mib.close()


def mib_endpoint(host, port):
    """Resolve the MIB receiver IPv4 address in the hotspot."""
    infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
    return infos[0][4][0], port
