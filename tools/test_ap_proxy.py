"""Offline Mac-relay test using simulated iPhone and MIB endpoints.

Both endpoints run on one host. The port forwarders use a +1000 offset to
avoid conflicts; the historical vehicle relay used zero offset.
"""
import binascii
import hashlib
import plistlib
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ap_pair  # noqa: E402
import ap_proxy  # noqa: E402
from srptools import SRPClientSession, SRPContext  # noqa: E402
from srptools.constants import PRIME_3072, PRIME_3072_GEN  # noqa: E402

OFFSET = 1000
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print(f"FAIL {name} {info}")


def free_port(family=socket.AF_INET, typ=socket.SOCK_STREAM, host="127.0.0.1"):
    """Find a port free on both the host and the offset listener."""
    while True:
        s = socket.socket(family, typ)
        s.bind((host, 0))
        p = s.getsockname()[1]
        s.close()
        if p + OFFSET >= 65536:
            continue
        try:
            t = socket.socket(socket.AF_INET6, typ)
            t.bind(("::", p + OFFSET))
            t.close()
            return p
        except OSError:
            continue


def tlv(*items):
    out = b""
    for t, v in items:
        v = bytes([v]) if isinstance(v, int) else v
        for i in range(0, max(len(v), 1), 255):
            c = v[i:i + 255]
            out += bytes([t, len(c)]) + c
    return out


def rtsp(method, path, body=b"", cseq=0, ctype="application/octet-stream"):
    return (f"{method} {path} RTSP/1.0\r\nContent-Length: {len(body)}\r\nContent-Type: {ctype}\r\n"
            f"CSeq: {cseq}\r\nUser-Agent: AirPlay/1005.13.1\r\n\r\n").encode() + body


# ---------------------------------------------------------------- Simulated MIB

class FakeMIB:
    def __init__(self):
        self.ctl = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.ctl.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.ctl.bind(("127.0.0.1", 0))
        self.ctl.listen(4)
        self.port = self.ctl.getsockname()[1]
        self.data_port = free_port()
        self.timing_port = free_port(typ=socket.SOCK_DGRAM)
        self.data = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.data.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.data.bind(("127.0.0.1", self.data_port))
        self.data.listen(2)
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp.bind(("127.0.0.1", self.timing_port))
        self.requests = []
        self.iphone_timing = None
        for fn in (self._ctl, self._data, self._udp):
            threading.Thread(target=fn, daemon=True).start()

    def _ctl(self):
        while True:
            conn, _ = self.ctl.accept()
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn):
        buf = b""
        while True:
            try:
                chunk = conn.recv(65536)
            except OSError:
                return
            if not chunk:
                return
            buf += chunk
            while True:
                m = ap_pair.split_request(buf)
                if not m:
                    break
                head, body, buf = m
                self.requests.append((head, body))
                first = head.split("\r\n", 1)[0]
                if " /auth-setup " in first:
                    resp = ap_pair.response(head, b"\x55" * 32 + b"\x66" * 1000)  # > 1024 Byte gesamt
                elif first.startswith("SETUP "):
                    req = plistlib.loads(body)
                    self.iphone_timing = req.get("timingPort")
                    pl = plistlib.dumps({"eventPort": 0, "timingPort": self.timing_port,
                                         "streams": [{"type": 110, "dataPort": self.data_port}]},
                                        fmt=plistlib.FMT_BINARY)
                    resp = ap_pair.response(head, pl, "application/x-apple-binary-plist")
                else:
                    resp = ap_pair.response(head, b"ok")
                conn.sendall(resp)

    def _data(self):
        while True:
            conn, _ = self.data.accept()
            d = conn.recv(1024)
            conn.sendall(d.upper())
            conn.close()

    def _udp(self):
        while True:
            d, src = self.udp.recvfrom(2048)
            self.udp.sendto(b"echo:" + d, src)


# ---------------------------------------------------------------- simuliertes iPhone

class Client:
    def __init__(self, port, pin="3939"):
        self.s = socket.create_connection(("::1", port), timeout=5)
        self.pin = pin
        self.cipher = None
        self.buf = b""

    def recv_msg(self):
        while True:
            m = ap_pair.split_request(self.buf)
            if m:
                head, body, self.buf = m
                return head, body
            chunk = self.s.recv(65536)
            if not chunk:
                raise RuntimeError("geschlossen")
            self.buf += self.cipher.feed(chunk) if self.cipher else chunk

    def send(self, data):
        self.s.sendall(self.cipher.encrypt(data) if self.cipher else data)

    def pair(self):
        ctx = SRPContext("Pair-Setup", self.pin, prime=PRIME_3072, generator=PRIME_3072_GEN,
                         hash_func=hashlib.sha512)
        self.send(rtsp("POST", "/pair-setup", tlv((0, 0), (6, 1), (19, 0x10)), 0))
        _, body = self.recv_msg()
        m2 = ap_pair.tlv_decode(body)
        sess = SRPClientSession(ctx)
        sess.process(m2[3].hex(), m2[2].hex())
        self.send(rtsp("POST", "/pair-setup", tlv((6, 3), (3, binascii.unhexlify(sess.public)),
                                                  (4, binascii.unhexlify(sess.key_proof))), 1))
        _, body = self.recv_msg()
        m4 = ap_pair.tlv_decode(body)
        if 4 not in m4 or not sess.verify_proof(binascii.hexlify(m4[4])):
            return False
        self.cipher = ap_pair.ControlCipher(binascii.unhexlify(sess.key), server=False)
        if self.buf:
            self.buf = self.cipher.feed(self.buf)
        return True


# ---------------------------------------------------------------- Vermittler starten

def start_proxy(mib, idle=3.0):
    lst = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
    lst.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    lst.bind(("::1", 0))
    lst.listen(4)
    port = lst.getsockname()[1]
    out = Path(tempfile.mkdtemp(prefix="wcp-proxy-test-"))
    events = []

    def report(kind, text, raw):
        events.append((kind, text))

    state = {}

    def run():
        conn, peer = lst.accept()
        fw = ap_proxy.Forwarders(None, "127.0.0.1", peer, offset=OFFSET)
        sess = ap_proxy.ProxySession(conn, peer, ("127.0.0.1", mib.port), out, report, 1, fw)
        fw.s = sess
        state["fw"], state["sess"] = fw, sess
        sess.run(pair_wait_s=5, idle_s=idle)
        conn.close()
        fw.stop.set()

    t = threading.Thread(target=run, daemon=True)
    t.start()
    return port, events, out, t, state


mib = FakeMIB()

# 1) Pairing, control channel, SETUP ports, and media relay
port, events, out, t, state = start_proxy(mib)
c = Client(port)
check("Pairing through relay", c.pair())
c.send(rtsp("POST", "/auth-setup", b"\x01" + b"\x11" * 32, 2))
head, body = c.recv_msg()
check("auth-setup reaches MIB in plaintext", any(" /auth-setup " in h and b == b"\x01" + b"\x11" * 32
                                             for h, b in mib.requests))
check("auth-setup response decrypted", head.startswith("RTSP/1.0 200") and body == b"\x55" * 32 + b"\x66" * 1000)
check("CSeq preserved", "CSeq: 2" in head)

iphone_udp = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
iphone_udp.bind(("::1", 0))
iphone_timing = iphone_udp.getsockname()[1]
iphone_udp.close()
iphone_udp = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
iphone_udp.bind(("::1", free_port(socket.AF_INET6, socket.SOCK_DGRAM, "::1")))
iphone_timing = iphone_udp.getsockname()[1]
setup = plistlib.dumps({"timingPort": iphone_timing, "sessionUUID": "X"}, fmt=plistlib.FMT_BINARY)
c.send(rtsp("SETUP", "rtsp://x/1", setup, 3, "application/x-apple-binary-plist"))
head, body = c.recv_msg()
resp = plistlib.loads(body)
check("SETUP response plist", resp["streams"][0]["dataPort"] == mib.data_port)
check("SETUP reaches MIB unchanged", mib.iphone_timing == iphone_timing)
time.sleep(0.5)
fw = state["fw"]
check("Forwarder for dataPort", mib.data_port in fw.ports, fw.ports)
check("Forwarder for timingPort MIB", mib.timing_port in fw.ports, fw.ports)
check("Forwarder for timingPort iPhone", iphone_timing in fw.ports, fw.ports)

# TCP iPhone to MIB (dataPort)
d = socket.create_connection(("::1", mib.data_port + OFFSET), timeout=3)
d.sendall(b"picturestream")
check("TCP dataPort round trip", d.recv(100) == b"PICTURESTREAM")
d.close()

# UDP iPhone to MIB and back (MIB timingPort)
u = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
u.settimeout(3)
u.sendto(b"ntp", ("::1", mib.timing_port + OFFSET))
try:
    data, src = u.recvfrom(100)
except socket.timeout:
    data = b""
check("UDP to MIB and return", data == b"echo:ntp", data)
u.close()

# UDP MIB to iPhone (iPhone timingPort)
iphone_udp.settimeout(3)
mib.udp.sendto(b"timequery", ("127.0.0.1", iphone_timing + OFFSET))
try:
    data, _ = iphone_udp.recvfrom(100)
except socket.timeout:
    data = b""
check("UDP from MIB to iPhone", data == b"timequery", data)

# Long request across multiple frames
big = bytes(range(256)) * 20
c.send(rtsp("POST", "/command", big, 4))
head, body = c.recv_msg()
check("long request complete at MIB", any(" /command " in h and b == big for h, b in mib.requests))
c.s.close()
t.join(10)
check("session ends on close", not t.is_alive())
texts = " | ".join(x[1] for x in events)
check("log includes plist ports", "dataPort" in texts and "timingPort" in texts, texts[:300])
check("log omits key bytes", "\\x55" not in texts)
files = sorted(p.name for p in out.iterdir())
check("raw data in private output", any(f.endswith(".plist.txt") for f in files) and any("up" in f for f in files), files)

# 2) Wrong code: no channel or MIB connection
n_before = len(mib.requests)
port, events, out, t, state = start_proxy(mib)
c = Client(port, pin="0000")
check("wrong code fails", not c.pair())
c.s.close()
t.join(10)
check("no relay without pairing", len(mib.requests) == n_before)
check("no MIB connection reported", not any(k == "mib" for k, _ in events), events)

# 3) Plaintext without pairing is forwarded unchanged
port, events, out, t, state = start_proxy(mib)
c = Client(port)
c.send(rtsp("GET", "/info", b"", 7))
head, body = c.recv_msg()
check("plaintext /info forwarded", head.startswith("RTSP/1.0 200") and body == b"ok")
check("plaintext at MIB", any(" /info " in h for h, _ in mib.requests))
c.s.close()
t.join(10)

# 4) Idle timeout ends the session
port, events, out, t, state = start_proxy(mib, idle=1.0)
c = Client(port)
c.pair()
t.join(10)
check("idle timeout ends session", not t.is_alive() and any("without traffic" in x for _, x in events), events[-2:])
c.s.close()

# 5) Helper functions
pl = {"a": 1, "streams": [{"dataPort": 7000, "x": {"controlPort": 7001}}], "timingPort": 0, "flag": True}
check("find_ports", ap_proxy.find_ports(pl) == {"/streams[0]/dataPort": 7000, "/streams[0]/x/controlPort": 7001})
check("keys_of omits values", "7000" not in ap_proxy.keys_of(pl) and "dataPort" in ap_proxy.keys_of(pl))

print(f"{ok}/{ok + fail} checks passed")
sys.exit(1 if fail else 0)
