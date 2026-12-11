"""Offline transient-pairing checks against an independent srptools client.

Requires cryptography and srptools. Uses synthetic requests over a local
socket pair; no vehicle, iPhone, or network receiver is involved.
"""
import binascii
import hashlib
import socket
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ap_pair  # noqa: E402

from cryptography.hazmat.primitives import hashes  # noqa: E402
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305  # noqa: E402
from cryptography.hazmat.primitives.kdf.hkdf import HKDF  # noqa: E402
from srptools import SRPClientSession, SRPContext  # noqa: E402
from srptools.constants import PRIME_3072, PRIME_3072_GEN  # noqa: E402

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print(f"FAIL {name} {info}")


# ---------------------------------------------------------------- Client

def tlv(*items):
    out = b""
    for t, v in items:
        v = bytes([v]) if isinstance(v, int) else v
        for i in range(0, max(len(v), 1), 255):
            c = v[i:i + 255]
            out += bytes([t, len(c)]) + c
    return out


def untlv(data):
    out, i, last = {}, 0, None
    while i < len(data):
        t, n = data[i], data[i + 1]
        v = data[i + 2:i + 2 + n]
        out[t] = out[t] + v if t == last else v
        last = t
        i += 2 + n
    return out


def rtsp(path, body, cseq):
    return (f"POST {path} RTSP/1.0\r\nX-Apple-HKP: 4\r\nContent-Length: {len(body)}\r\n"
            f"Content-Type: application/octet-stream\r\nCSeq: {cseq}\r\n"
            f"User-Agent: AirPlay/1005.13.1\r\n\r\n").encode() + body


def read_response(sock):
    data = b""
    while True:
        r = ap_pair.split_request(data)
        if r:
            return r
        chunk = sock.recv(65536)
        if not chunk:
            raise RuntimeError("connection closed")
        data += chunk


class ClientCipher:
    def __init__(self, secret):
        def k(info):
            return HKDF(algorithm=hashes.SHA512(), length=32, salt=b"Control-Salt", info=info).derive(secret)
        self.tx = ChaCha20Poly1305(k(b"Control-Write-Encryption-Key"))
        self.n = 0

    def enc(self, data):
        out = b""
        for i in range(0, len(data), 1024):
            b = data[i:i + 1024]
            aad = len(b).to_bytes(2, "little")
            out += aad + self.tx.encrypt(b"\0" * 4 + self.n.to_bytes(8, "little"), b, aad)
            self.n += 1
        return out


def client(sock, pin="3939", after=None, result=None):
    try:
        _client(sock, pin, after, result)
    except Exception as e:  # report in test
        result["exc"] = repr(e)
        sock.close()


def _client(sock, pin, after, result):
    ctx = SRPContext("Pair-Setup", pin, prime=PRIME_3072, generator=PRIME_3072_GEN, hash_func=hashlib.sha512)
    sock.sendall(rtsp("/pair-setup", tlv((0, 0), (6, 1), (19, 0x10)), 0))
    head, body, _ = read_response(sock)
    m2 = untlv(body)
    result["m2"] = (head, m2)
    sess = SRPClientSession(ctx)
    sess.process(m2[3].hex(), m2[2].hex())
    a = binascii.unhexlify(sess.public)
    proof = binascii.unhexlify(sess.key_proof)
    sock.sendall(rtsp("/pair-setup", tlv((6, 3), (3, a), (4, proof)), 1))
    head, body, _ = read_response(sock)
    m4 = untlv(body)
    result["m4"] = m4
    if 4 in m4:
        result["server_ok"] = sess.verify_proof(binascii.hexlify(m4[4]))
        result["secret"] = binascii.unhexlify(sess.key)
        if after:
            sock.sendall(ClientCipher(result["secret"]).enc(after))
    sock.close()


def run(pin="3939", after=None, split=False):
    srv, cli = socket.socketpair()
    reports = []
    result = {}
    t = threading.Thread(target=client, args=(cli, pin, after, result))
    t.start()
    firsts = ap_pair.serve(srv, lambda kind, text, raw: reports.append((kind, text, raw)), wait_s=5)
    t.join(10)
    srv.close()
    return firsts, reports, result


# ---------------------------------------------------------------- Tests

def main():

    # TLV8
    long = bytes(range(256)) * 2
    d = ap_pair.tlv_decode(ap_pair.tlv_encode((6, 2), (3, long), (2, b"\x01" * 16)))
    check("tlv long value", d[3] == long and d[6] == b"\x02" and d[2] == b"\x01" * 16)
    check("tlv matches client", ap_pair.tlv_encode((3, long)) == tlv((3, long)))
    check("tlv empty value", ap_pair.tlv_decode(ap_pair.tlv_encode((5, b""))) == {5: b""})
    try:
        ap_pair.tlv_decode(b"\x06\x05\x01")
        check("tlv truncated", False)
    except ValueError:
        check("tlv truncated", True)

    # Repeated complete sessions with random salts and keys
    info = (b"GET /info RTSP/1.0\r\nCSeq: 2\r\nContent-Length: 1500\r\n"
            b"User-Agent: AirPlay/1005.13.1\r\n\r\n" + b"x" * 1500)
    for i in range(12):
        firsts, reports, result = run(after=info)
        kinds = [r[0] for r in reports]
        check(f"run{i} server_ok", result.get("server_ok") is True, result.get("m4"))
        check(f"run{i} secret", "secret" in result and len(result["secret"]) == 64)
        check(f"run{i} m2", len(result["m2"][1][3]) == 384 and len(result["m2"][1][2]) == 16
              and result["m2"][0].startswith("RTSP/1.0 200 OK") and "CSeq: 0" in result["m2"][0])
        check(f"run{i} sequence", kinds[:4] == ["plain", "pair", "plain", "pair"], kinds)
        check(f"run{i} encrypted", firsts[-1] == "GET /info RTSP/1.0" and "encrypted" in kinds, firsts)
        kr = [r for r in reports if r[0] == "encrypted"]
        check(f"run{i} body", kr and kr[0][2].endswith(b"x" * 1500), len(kr[0][2]) if kr else None)

    # Wrong code: M4 error and no encrypted channel
    firsts, reports, result = run(pin="1234", after=info)
    check("wrong code error", result["m4"].get(7) == b"\x02" and 4 not in result["m4"], result["m4"])
    check("wrong code no encryption", "encrypted" not in [r[0] for r in reports])
    check("wrong code report", any("invalid" in r[1] for r in reports if r[0] == "pair"))

    # Server to client direction decoded by ControlCipher(server=False)
    sec = b"\x11" * 64
    s, c = ap_pair.ControlCipher(sec, server=True), ap_pair.ControlCipher(sec, server=False)
    msg = b"RTSP/1.0 200 OK\r\n\r\n" + b"y" * 3000
    check("reverse direction", c.feed(s.encrypt(msg)) == msg)
    enc = ap_pair.ControlCipher(sec, server=True).encrypt(msg)
    c3 = ap_pair.ControlCipher(sec, server=False)
    part = b"".join(c3.feed(enc[i:i + 7]) for i in range(0, len(enc), 7))
    check("incremental frames", part == msg)

    # Response headers
    h = ap_pair.response("POST /pair-setup RTSP/1.0\r\nCSeq: 7", b"ab").decode()
    check("RTSP response", h.startswith("RTSP/1.0 200 OK\r\n") and "CSeq: 7" in h and "Content-Length: 2" in h)
    h = ap_pair.response("GET /x HTTP/1.1", b"").decode()
    check("HTTP response", h.startswith("HTTP/1.1 200 OK") and "CSeq" not in h)

    print(f"{ok}/{ok + fail} checks passed")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
