"""Mac receiver and CarPlay Control API probe used through Phase P1.

Modes: home advertises a test receiver and invites the iPhone; car observes
and invites toward the stock receiver; golf advertises a same-identity test
receiver in the vehicle hotspot. --pairing enables pairing TXT, --answer
handles transient pairing, --invite sends the control invitation, and --proxy
relays decrypted control traffic to the stock receiver. Raw captures are
written under ~/WCP-private/ (or --output DIR) and must be reviewed before sharing.

The car mode uses read-only Telnet via the pinned upstream WirelessBridge
Session helper. No mode installs files on the head unit.
"""
import random
import re
import select
import socket
import subprocess
import sys
import time
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "upstream" / "mib-std2-wirelessbridge"))

MIB_HOST = "192.168.2.1"
MIB_ALLOWED = {"arp -an", "sloginfo | grep -i airplay"}
WAIT_S = 40
WIFI_ONLY = False  # --wifi-only: test receiver nur im WLAN
IFNAME = None
PAIRING = False
FEATURES = None  # --features: feature bits frei setzen
MIB_FEATURES = "0x444C0B80,0x1"  # gemessen am MIB receiver (210.81)
PAIRING_FEATURES = "0x444C0B80,0x14061"
PORT_ARG = None
VARIANT = "mib"  # --variant (golf): mib or pairing
DEVICEID_ARG = None  # --deviceid (golf): device ID statt aus der MIB-advertisement
GOLF_WAIT_S = 180  # --wait (golf)
ANSWER = False  # --answer: /pair-setup transient beantworten (tools/ap_pair.py)
INVITE = False  # --invite (golf): nach der advertisement wie das Fahrzeug invite
PROXY = False  # --proxy: Pairing auf dem Mac, dann alles an den MIB receiver weiterreichen (P1)
MIB_ARG = None
MIB_TARGET = None
PROXY_IDLE_S = 120  # --idle (proxy): close after this many seconds without traffic
INVITE_DELAY_S = 5
MAC_RE = re.compile(r"(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}")

out = None


def say(msg=""):
    print(MAC_RE.sub("<MAC>", str(msg)), flush=True)


def log(name, text):
    with open(out / name, "a", encoding="utf-8") as f:
        f.write(text if text.endswith("\n") else text + "\n")


def receiver_id(mac):
    """Convert a six-byte receiver device ID to its decimal value."""
    hexdigits = re.sub(r"[^0-9A-Fa-f]", "", mac)
    if len(hexdigits) != 12:
        raise ValueError("expected six-byte device ID: " + mac)
    return str(int(hexdigits, 16))


def connect_request(host_header, rid):
    return (
        "GET /ctrl-int/1/connect HTTP/1.1\r\n"
        f"Host: {host_header}\r\n"
        "User-Agent: AirPlay/210.81\r\n"
        f"AirPlay-Receiver-Device-ID: {rid}\r\n"
        "Connection: close\r\n\r\n"
    )


def dns_sd(args, seconds):
    """Run dns-sd for a fixed interval and return its output."""
    p = subprocess.Popen(["dns-sd", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(seconds)
    p.terminate()
    text = p.communicate(timeout=5)[0]
    log("dns-sd.txt", "$ dns-sd " + " ".join(args) + "\n" + text)
    return text


def browse(service, seconds=4):
    """List service instances with their interface indexes."""
    found = []
    for line in dns_sd(["-B", service, "local."], seconds).splitlines():
        parts = line.split(None, 6)
        if len(parts) == 7 and parts[1] == "Add":
            item = (parts[6].strip(), parts[3])
            if item not in found:
                found.append(item)
    return found


def resolve(name, service, seconds=4):
    """Resolve one instance to host, port, and TXT fields."""
    text = dns_sd(["-L", name, service, "local."], seconds)
    m = re.search(r"can be reached at (\S+):(\d+)", text)
    if not m:
        return None
    txt = dict(re.findall(r"(\w+)=(\S+)", text.split(m.group(0), 1)[1]))
    return m.group(1).rstrip("."), int(m.group(2)), txt


def ctrl_endpoint():
    """Find and resolve the iPhone CarPlay control service."""
    found = browse("_carplay-ctrl._tcp", 8)
    if not found:
        raise SystemExit("Stopped: no _carplay-ctrl._tcp found; check the unlocked iPhone connection")
    name, ifindex = found[0]
    r = resolve(name, "_carplay-ctrl._tcp")
    if not r:
        raise SystemExit("Stopped: could not resolve _carplay-ctrl._tcp")
    host, port, _ = r
    say(f"OK  iPhone control service: port {port} (interface {ifindex})")
    return host, port


def invite(addrs, port, rid):
    """Send a control invitation to candidate addresses."""
    last = None
    for family, sockaddr in addrs:
        host = sockaddr[0].split("%")[0]
        host_header = f"[{host}]:{port}" if family == socket.AF_INET6 else f"{host}:{port}"
        req = connect_request(host_header, rid)
        try:
            s = socket.socket(family, socket.SOCK_STREAM)
            s.settimeout(5)
            s.connect(sockaddr)
            s.sendall(req.encode())
            buf = b""
            while len(buf) < 4096:
                chunk = s.recv(4096)
                if not chunk:
                    break
                buf += chunk
            s.close()
            resp = buf.decode("latin1")
            log("invite.txt", f"> to {sockaddr}\n{req}< response:\n{resp}\n")
            status = resp.split("\r\n", 1)[0] if resp else "(empty response)"
            say(f"OK  invitation sent to {'IPv6' if family == socket.AF_INET6 else host}, response: {status}")
            return status
        except OSError as e:
            last = e
            log("invite.txt", f"> to {sockaddr}: error {e}\n")
    raise SystemExit(f"Stopped: invitation could not be delivered ({last}).")


def addrs_for(host, port):
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    infos.sort(key=lambda i: i[0] != socket.AF_INET)  # IPv4 zuerst
    return [(i[0], i[4]) for i in infos]



def register_scoped(ifname, name, regtype, port, txt):
    """Register Bonjour on one interface and return its service reference."""
    import ctypes
    lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
    ref = ctypes.c_void_p()
    txt_bytes = b"".join(bytes([len(t.encode())]) + t.encode() for t in txt)
    reply = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int32,
                             ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p)
    state = {}
    cb = reply(lambda *a: state.setdefault("err", a[2]))
    err = lib.DNSServiceRegister(ctypes.byref(ref), ctypes.c_uint32(0), ctypes.c_uint32(socket.if_nametoindex(ifname)),
                                 name.encode(), regtype.encode(), None, None, ctypes.c_uint16(socket.htons(port)),
                                 ctypes.c_uint16(len(txt_bytes)), txt_bytes, cb, None)
    if err:
        raise SystemExit(f"Stopped: DNSServiceRegister error {err}")
    fd = lib.DNSServiceRefSockFD(ref)
    if select.select([fd], [], [], 5)[0]:
        lib.DNSServiceProcessResult(ref)
    if state.get("err", -1) != 0:
        raise SystemExit(f"Stopped: Bonjour registration failed on {ifname} ({state.get('err')})")
    return lib, ref, cb


def wifi_if():
    """Find the Mac Wi-Fi interface and IPv4 address."""
    text = subprocess.run(["ifconfig"], capture_output=True, text=True).stdout
    if IFNAME:
        m = re.search(rf"(?ms)^{re.escape(IFNAME)}:.*?^\s+inet (\d+\.\d+\.\d+\.\d+) ", text)
        if not m:
            raise SystemExit(f"Stopped: {IFNAME} has no IPv4 address")
        return IFNAME, m.group(1)
    ip = mac_ip()
    cur = None
    for line in text.splitlines():
        if line and not line[0].isspace():
            cur = line.split(":")[0]
        elif f"inet {ip} " in line:
            return cur, ip
    raise SystemExit("Stopped: Mac hotspot interface not found")


def pairing_txt():
    """Create fresh pi and pk fields for the test receiver."""
    import uuid
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    pk = Ed25519PrivateKey.generate().public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return [f"pi={uuid.uuid4()}", f"pk={pk.hex()}"]


def scoped_receiver(name, txt):
    """Bind a test receiver socket and Bonjour service to one Wi-Fi interface."""
    ifname, ip = wifi_if()
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind((ip, 0))
    listener.listen(8)
    port = listener.getsockname()[1]
    scoped = register_scoped(ifname, name, "_airplay._tcp", port, txt)
    return listener, port, scoped, ifname


def home(host_arg=None):
    if PROXY:
        proxy_target()
    fake = "02:" + ":".join("%02X" % random.randrange(256) for _ in range(5))
    features = FEATURES or (PAIRING_FEATURES if PAIRING else MIB_FEATURES)
    txt = [f"deviceid={fake}", f"features={features}", "flags=0x4", "model=WCPProbe", "srcvers=210.81"]
    if PAIRING:
        txt += pairing_txt()
    say(f"OK  feature bits {features}{' with pi/pk' if PAIRING else ''}")
    if WIFI_ONLY:
        listener, port, scoped, ifname = scoped_receiver("WCP-Probe", txt)
        reg = None
        say(f"OK  test receiver advertised only on {ifname}")
    else:
        listener = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
        listener.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("::", 0))
        listener.listen(8)
        port = listener.getsockname()[1]
        scoped = None
        reg = subprocess.Popen(["dns-sd", "-R", "WCP-Probe", "_airplay._tcp", "local.", str(port), *txt],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log("receiver.txt", f"test receiver on port {port}, TXT {txt}")
    say(f"OK  WCP-Probe advertised (port {port}, fresh local ID)")
    try:
        time.sleep(3)
        if host_arg and PORT_ARG:
            cport, addrs = PORT_ARG, []
        else:
            host, cport = ctrl_endpoint()
            addrs = addrs_for(host, cport)
        target = [(socket.AF_INET, (host_arg, cport))] if host_arg else addrs
        invite(target, cport, receiver_id(fake))
        watch(listener, WAIT_S, {a[1][0].split("%")[0] for a in addrs})
    finally:
        if reg:
            reg.terminate()
        if scoped:
            scoped[0].DNSServiceRefDeallocate(scoped[1])
        listener.close()
        say("OK  test receiver unregistered")


def answer_pairing(conn, n):
    """Handle transient pairing and report decrypted requests privately."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import ap_pair
    k = {"n": 0}

    def report(kind, text, raw):
        if kind in ("plain", "encrypted"):
            k["n"] += 1
            name = f"verbindung{n}-anfrage{k['n']}-{kind}.bin"
            (out / name).write_bytes(raw)
            head = raw.split(b"\r\n\r\n", 1)[0].decode("latin1")
            ctype = re.search(r"(?im)^Content-Type: *(.*)$", head)
            clen = re.search(r"(?im)^Content-Length: *(\d+)", head)
            extra = f", {ctype.group(1).strip()}" if ctype else ""
            extra += f", {clen.group(1)} Byte" if clen else ""
            log("receiver.txt", f"[{kind}] {text}{extra} -> {name}")
            say(f"{'!!' if kind == 'encrypted' else '  '}  {'encrypted' if kind == 'encrypted' else 'plaintext'}: {text}{extra}")
        else:
            log("receiver.txt", f"[{kind}] {text}")
            say(f"    {kind}: {text}")

    return ap_pair.serve(conn, report, wait_s=15)


def watch(listener, seconds, phone_ips):
    """Observe test-receiver connections and classify the first request."""
    if PROXY:
        return proxy_watch(listener, seconds)
    say(f"..  waiting {seconds} s for an iPhone connection to the test receiver")
    end = time.time() + seconds
    hits = iphone = 0
    while time.time() < end:
        r, _, _ = select.select([listener], [], [], max(0, end - time.time()))
        if not r:
            break
        conn, peer = listener.accept()
        hits += 1
        if ANSWER:
            log("receiver.txt", f"--- connection {hits} from {peer}, answering pairing")
            say(f"!!  connection {hits} from {peer[0].removeprefix('::ffff:')}, answering pairing")
            firsts = answer_pairing(conn, hits)
            conn.close()
            if any(" /pair-setup " in f for f in firsts):
                iphone += 1
            continue
        conn.settimeout(3)
        data = b""
        try:
            while len(data) < 8192:
                chunk = conn.recv(8192)
                if not chunk:
                    break
                data += chunk
                if b"\r\n\r\n" in data:
                    hdr, body = data.split(b"\r\n\r\n", 1)
                    cl = re.search(rb"(?im)^Content-Length: *(\d+)", hdr)
                    if not cl or len(body) >= min(int(cl.group(1)), 8192):
                        break
        except OSError:
            pass
        conn.close()
        head, _, body = data.partition(b"\r\n\r\n")
        head = head.decode("latin1")
        log("receiver.txt", f"--- connection {hits} from {peer}\n{head}\n(total bytes: {len(data)})")
        if body and "/pair-" in head.split("\r\n", 1)[0]:
            log("receiver.txt", "body (TLV8, first 64 bytes): " + body[:64].hex())
            say("    TLV " + tlv_summary(body))
        first = head.split("\r\n", 1)[0] if head else f"(no readable request, {len(data)} Byte)"
        ua = re.search(r"(?im)^User-Agent: *(.*)$", head)
        ua = ua.group(1).strip() if ua else "no User-Agent"
        ip = peer[0].removeprefix("::ffff:").split("%")[0]
        if ip in phone_ips:
            src = "iPhone over USB"
        elif ua.startswith("AirPlay/"):
            src = "likely iPhone over WLAN"
        else:
            src = "other device"
        if src != "other device":
            iphone += 1
        say(f"{'!!' if src != 'other device' else '  '}  connection {hits} ({src}, {ua}): {first}")
    if not iphone:
        say("--  no iPhone connection to the test receiver")
    return iphone


def proxy_target():
    """Find the MIB receiver target for proxy mode."""
    global MIB_TARGET
    if MIB_TARGET:
        return MIB_TARGET
    import ap_proxy
    if MIB_ARG:
        host, _, port = MIB_ARG.rpartition(":")
        MIB_TARGET = (host, int(port))
    else:
        if not [n for n in browse("_airplay._tcp") if n[0] == "CarPlay"]:
            raise SystemExit("Stopped: MIB CarPlay service not found; check the Mac hotspot connection")
        r = resolve("CarPlay", "_airplay._tcp")
        if not r:
            raise SystemExit("Stopped: could not resolve MIB receiver")
        MIB_TARGET = ap_proxy.mib_endpoint(r[0], r[1])
    say(f"OK  relay target is the MIB receiver {MIB_TARGET[0]}:{MIB_TARGET[1]}")
    return MIB_TARGET


def proxy_watch(listener, seconds):
    """Relay each connection in its own thread until its idle deadline."""
    import threading
    import ap_proxy
    mib = proxy_target()

    def report(kind, text, raw):
        log("receiver.txt", f"[{kind}] {text}")
        mark = "!!" if kind in ("pair", "mib", "nachricht", "klar") else "  "
        say(f"{mark}  {text}")

    say(f"..  waiting {seconds} s for an iPhone connection (MIB relay)")
    end = time.time() + seconds
    threads, fw, hits = [], None, 0
    while time.time() < end or any(t.is_alive() for t in threads):
        r, _, _ = select.select([listener], [], [], 1.0)
        if not r:
            continue
        conn, peer = listener.accept()
        hits += 1
        if fw is None:
            fw = ap_proxy.Forwarders(None, mib[0], peer)
        sess = ap_proxy.ProxySession(conn, peer, mib, out, report, hits, fw)
        fw.s = sess if fw.s is None else fw.s
        log("receiver.txt", f"--- connection {hits} from {peer}, Vermittler")
        say(f"!!  connection {hits} from {peer[0].removeprefix('::ffff:')}")

        def run(sess=sess, conn=conn):
            try:
                sess.run(idle_s=PROXY_IDLE_S)
            finally:
                conn.close()
        t = threading.Thread(target=run, daemon=True)
        t.start()
        threads.append(t)
        end = max(end, time.time() + 30)
    if fw:
        fw.stop.set()
        for k, (n, b) in sorted(fw.stats.items()):
            say(f"    {k}: {n} packets/blocks, {b} Byte")
            log("receiver.txt", f"[statistics] {k}: {n}, {b} Byte")
    if not hits:
        say("--  no iPhone connection to the test receiver")
    return hits


def tlv_summary(body):
    """Summarize TLV8 types and short values."""
    names = {0: "Method", 6: "State", 19: "Flags"}
    parts, i = [], 0
    while i + 2 <= len(body):
        t, n = body[i], body[i + 1]
        v = body[i + 2:i + 2 + n]
        parts.append(f"{names.get(t, t)}={v.hex()}" if t in names else f"{t}[{n}]")
        i += 2 + n
    return ", ".join(parts) or "(empty)"



class MIB:
    def __init__(self):
        mib_user = os.environ.get("WCP_MIB_USER")
        mib_password = os.environ.get("WCP_MIB_PASSWORD")
        if not mib_user or not mib_password:
            raise SystemExit("Set WCP_MIB_USER and WCP_MIB_PASSWORD for read-only car mode")
        try:
            from installer.transport import Session, wait_prompt
        except ImportError as error:
            raise SystemExit("Read-only car mode requires the pinned WirelessBridge checkout") from error
        try:
            socket.create_connection((MIB_HOST, 23), timeout=5).close()
        except OSError:
            raise SystemExit(f"Stopped: {MIB_HOST}:23 unreachable; check the Mac hotspot connection")
        self.tn = Session(MIB_HOST, 23)
        wait_prompt(self.tn, b"login:")
        self.tn.send(mib_user)
        wait_prompt(self.tn, b"Password:")
        self.tn.send(mib_password)
        wait_prompt(self.tn, b"#")

    def sh(self, cmd, tag):
        from installer.transport import read_command
        if cmd not in MIB_ALLOWED:
            raise SystemExit("Stopped: command not allowed: " + cmd)
        data, rc = read_command(self.tn, cmd)
        text = data.decode("latin1")
        log(f"mib-{tag}.txt", f"$ {cmd}\n{text}\nrc={rc}")
        return text

    def close(self):
        self.tn.send("exit")
        self.tn.close()


def mac_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect((MIB_HOST, 9))
    ip = s.getsockname()[0]
    s.close()
    return ip


def car(host_arg):
    found = [n for n in browse("_airplay._tcp") if n[0] == "CarPlay"]
    if not found:
        raise SystemExit("Stopped: MIB CarPlay service not found; check the Mac hotspot connection")
    r = resolve("CarPlay", "_airplay._tcp")
    if not r or "deviceid" not in r[2]:
        raise SystemExit("Stopped: MIB receiver device ID unreadable.")
    rid = receiver_id(r[2]["deviceid"])
    say(f"OK  MIB CarPlay receiver: {r[0]}:{r[1]}, model={r[2].get('model')}")

    _, cport = ctrl_endpoint()
    m = MIB()
    try:
        arp = m.sh("arp -an", "vorher")
        hotspot = set(re.findall(r"\((\d+\.\d+\.\d+\.\d+)\) at [0-9a-f:]+ on wlan0", arp)) - {mac_ip()}
        if host_arg:
            host = host_arg
        elif len(hotspot) == 1:
            host = hotspot.pop()
        else:
            raise SystemExit(f"Stopped: {len(hotspot)} other hotspot clients; specify --host with the iPhone IP")
        say(f"OK  iPhone in hotspot: {host}")
        before = m.sh("sloginfo | grep -i airplay", "vorher").splitlines()
        invite([(socket.AF_INET, (host, cport))], cport, rid)
        say(f"..  waiting {WAIT_S} s before reading the MIB AirPlay log")
        time.sleep(WAIT_S)
        after = m.sh("sloginfo | grep -i airplay", "nachher").splitlines()
    finally:
        m.close()
    seen = set(before)
    new = [l for l in after if l not in seen and "sloginfo" not in l]
    if not new:
        say("--  no new AirPlay lines in the MIB log")
    for l in new[-40:]:
        say("    " + l.strip()[:220])


def golf_txt(mib_txt, variant):
    """Construct test TXT from measured MIB TXT, optionally adding pairing."""
    if "deviceid" not in mib_txt:
        raise SystemExit("Stopped: MIB receiver device ID unreadable.")
    order = ["deviceid", "features", "flags", "model", "srcvers"]
    txt = dict(mib_txt)
    if variant == "pairing":
        txt["features"] = PAIRING_FEATURES
    keys = order + sorted(k for k in txt if k not in order)
    out_txt = [f"{k}={txt[k]}" for k in keys if k in txt]
    if variant == "pairing":
        out_txt += pairing_txt()
    return out_txt


def golf():
    if VARIANT not in ("mib", "pairing"):
        raise SystemExit("Stopped: --variant must be mib or pairing.")
    if PROXY:
        proxy_target()
    if DEVICEID_ARG:
        receiver_id(DEVICEID_ARG)
        mib_txt = {"deviceid": DEVICEID_ARG, "features": MIB_FEATURES, "flags": "0x4",
                   "model": "VW3700", "srcvers": "210.81"}
        say("OK  using --deviceid; remaining TXT fields follow the MIB observation")
    else:
        found = [n for n in browse("_airplay._tcp") if n[0] == "CarPlay"]
        if not found:
            raise SystemExit("Stopped: MIB CarPlay service not found; check the Mac hotspot connection")
        r = resolve("CarPlay", "_airplay._tcp")
        if not r:
            raise SystemExit("Stopped: could not resolve MIB receiver")
        mib_txt = r[2]
        say(f"OK  MIB CarPlay receiver: {r[0]}:{r[1]}, features={mib_txt.get('features')}, model={mib_txt.get('model')}")
    txt = golf_txt(mib_txt, VARIANT)
    listener, port, scoped, ifname = scoped_receiver("WCP-Golf", txt)
    log("receiver.txt", f"variant {VARIANT}, receiver on {ifname} port {port}, TXT {txt}")
    feats = next(t for t in txt if t.startswith("features="))
    say(f"OK  WCP-Golf advertised on {ifname} (port {port}, vehicle device ID, "
        f"variant {VARIANT}, {feats}{', pi/pk' if VARIANT == 'pairing' else ''})")
    if INVITE:
        rid = receiver_id(next(t for t in txt if t.startswith("deviceid=")).split("=", 1)[1])
        say(f"..  waiting {INVITE_DELAY_S} s, then inviting the iPhone control service with vehicle device ID")
    else:
        say("..  Connect the iPhone to the Golf over Bluetooth (USB unplugged).")
    try:
        if INVITE:
            time.sleep(INVITE_DELAY_S)
            host, cport = ctrl_endpoint()
            invite(addrs_for(host, cport), cport, rid)
        n = watch(listener, GOLF_WAIT_S, set())
    finally:
        scoped[0].DNSServiceRefDeallocate(scoped[1])
        listener.close()
        say("OK  test receiver unregistered")
    return n


def main():
    global out
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("home", "car", "golf"):
        raise SystemExit(__doc__)
    host_arg = None
    if "--host" in sys.argv:
        host_arg = sys.argv[sys.argv.index("--host") + 1]
    global PORT_ARG, WIFI_ONLY, PAIRING, FEATURES, IFNAME, VARIANT, DEVICEID_ARG, GOLF_WAIT_S, ANSWER, INVITE, PROXY, MIB_ARG, PROXY_IDLE_S
    if "--variant" in sys.argv:
        VARIANT = sys.argv[sys.argv.index("--variant") + 1]
    if "--deviceid" in sys.argv:
        DEVICEID_ARG = sys.argv[sys.argv.index("--deviceid") + 1]
    ANSWER = "--answer" in sys.argv
    INVITE = "--invite" in sys.argv
    PROXY = "--proxy" in sys.argv
    if "--mib" in sys.argv:
        MIB_ARG = sys.argv[sys.argv.index("--mib") + 1]
    if "--idle" in sys.argv:
        PROXY_IDLE_S = int(sys.argv[sys.argv.index("--idle") + 1])
    if "--wait" in sys.argv:
        GOLF_WAIT_S = int(sys.argv[sys.argv.index("--wait") + 1])
    WIFI_ONLY = "--wifi-only" in sys.argv
    PAIRING = "--pairing" in sys.argv
    if "--features" in sys.argv:
        FEATURES = sys.argv[sys.argv.index("--features") + 1]
    if "--if" in sys.argv:
        IFNAME = sys.argv[sys.argv.index("--if") + 1]
    if "--port" in sys.argv:
        PORT_ARG = int(sys.argv[sys.argv.index("--port") + 1])
    out_arg = sys.argv[sys.argv.index("--output") + 1] if "--output" in sys.argv else None
    out = Path(out_arg).expanduser().resolve() if out_arg else \
          Path.home() / "WCP-private" / time.strftime("ctrlprobe-%Y%m%d-%H%M%S")
    if out == ROOT or ROOT in out.parents:
        raise SystemExit("Raw output must be outside this repository")
    out.mkdir(parents=True, mode=0o700)
    say(f"mode {mode}, raw data in {out}")
    if mode == "home":
        home(host_arg)
    elif mode == "car":
        car(host_arg)
    else:
        golf()


if __name__ == "__main__":
    main()
