"""Transient pairing server for an AirPlay/CarPlay test receiver.

Implements SRP-6a M1-M4 with the publicly described transient PIN and a
ChaCha20-Poly1305 encrypted control channel. The protocol is reconstructed
from community receivers and the historical iPhone M1 trace. It does not
store a long-term key or answer session requests after pairing.
"""
import hashlib
import os

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

N_3072 = int(
    "FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74"
    "020BBEA63B139B22514A08798E3404DDEF9519B3CD3A431B302B0A6DF25F1437"
    "4FE1356D6D51C245E485B576625E7EC6F44C42E9A637ED6B0BFF5CB6F406B7ED"
    "EE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3DC2007CB8A163BF05"
    "98DA48361C55D39A69163FA8FD24CF5F83655D23DCA3AD961C62F356208552BB"
    "9ED529077096966D670C354E4ABC9804F1746C08CA18217C32905E462E36CE3B"
    "E39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9DE2BCBF695581718"
    "3995497CEA956AE515D2261898FA051015728E5A8AAAC42DAD33170D04507A33"
    "A85521ABDF1CBA64ECFB850458DBEF0A8AEA71575D060C7DB3970F85A6E1E4C7"
    "ABF5AE8CDB0933D71E8C94E04A25619DCEE3D2261AD2EE6BF12FFA06D98A0864"
    "D87602733EC86A64521F2B18177B200CBBE117577A615D6C770988C0BAD946E2"
    "08E24FA074E5AB3143DB5BFCE0FD108E4B82D120A93AD2CAFFFFFFFFFFFFFFFF", 16)
G = 5
USER = b"Pair-Setup"
TRANSIENT_PIN = b"3939"

# TLV8-Typen (HomeKit/CoreUtils-Pairing)
T_METHOD, T_IDENTIFIER, T_SALT, T_PUBKEY, T_PROOF = 0, 1, 2, 3, 4
T_ENCRYPTED, T_STATE, T_ERROR, T_FLAGS = 5, 6, 7, 19
TLV_NAMES = {0: "Method", 1: "Identifier", 2: "Salt", 3: "Public key", 4: "Proof",
             5: "Encrypted", 6: "State", 7: "Error", 19: "Flags"}
ERR_AUTH = 2
FLAG_TRANSIENT = 0x10


# ---------------------------------------------------------------- TLV8

def tlv_decode(data):
    """Decode TLV8, joining consecutive chunks of a long value."""
    out, i, last = {}, 0, None
    while i + 2 <= len(data):
        t, n = data[i], data[i + 1]
        v = data[i + 2:i + 2 + n]
        if len(v) != n:
            raise ValueError("truncated TLV8")
        if t == last:
            out[t] += v
        else:
            out[t] = v
        last = t
        i += 2 + n
    if i != len(data):
        raise ValueError("TLV8 mit Restbytes")
    return out


def tlv_encode(*items):
    """Encode (type, bytes|int) items in order, splitting long values into 255-byte chunks."""
    out = bytearray()
    for t, v in items:
        if isinstance(v, int):
            v = bytes([v])
        if not v:
            out += bytes([t, 0])
        for i in range(0, len(v), 255):
            chunk = v[i:i + 255]
            out += bytes([t, len(chunk)]) + chunk
    return bytes(out)


def tlv_summary(data):
    try:
        d = tlv_decode(data)
    except ValueError as e:
        return f"(invalid TLV8: {e})"
    parts = []
    for t, v in d.items():
        name = TLV_NAMES.get(t, str(t))
        parts.append(f"{name}={v.hex()}" if len(v) <= 2 else f"{name}[{len(v)}]")
    return ", ".join(parts) or "(empty)"


# ---------------------------------------------------------------- SRP

def _b(n):
    """Encode an integer minimally, as srptools.int_to_bytes does."""
    return n.to_bytes(max(1, (n.bit_length() + 7) // 8), "big")


def _pad(n):
    return n.to_bytes(384, "big")


def _h(*parts):
    m = hashlib.sha512()
    for p in parts:
        m.update(_b(p) if isinstance(p, int) else p)
    return m.digest()


def _hi(*parts):
    return int.from_bytes(_h(*parts), "big")


class SrpServer:
    """SRP-6a server for the transient code."""

    def __init__(self, pin=TRANSIENT_PIN, salt=None, b=None):
        while True:
            self.salt = salt or os.urandom(16)
            if self.salt[0]:  # srptools encodes salt as an integer, without a leading zero
                break
            salt = None
        x = _hi(self.salt, _h(USER + b":" + pin))
        self.v = pow(G, x, N_3072)
        self.k = _hi(N_3072, _pad(G))
        while True:
            self.b = b or int.from_bytes(os.urandom(32), "big")
            self.B = (self.k * self.v + pow(G, self.b, N_3072)) % N_3072
            if self.B.bit_length() > 3064:  # full 384 bytes after minimal encoding
                break
            b = None
        self.K = None

    @property
    def public(self):
        return _b(self.B)

    def verify(self, a_bytes, m1):
        """Validate the client proof and return the server proof, or None."""
        A = int.from_bytes(a_bytes, "big")
        if A % N_3072 == 0:
            return None
        u = _hi(_pad(A), _pad(self.B))
        if u == 0:
            return None
        S = pow(A * pow(self.v, u, N_3072), self.b, N_3072)
        K = _h(S)
        hn_xor_hg = _hi(N_3072) ^ _hi(G)
        expect = _h(hn_xor_hg, _h(USER), int.from_bytes(self.salt, "big"), A, self.B, K)
        if expect != m1:
            return None
        self.K = K
        return _h(A, m1, K)


# ---------------------------------------------------------------- Cipher

def hkdf(secret, salt, info, length=32):
    return HKDF(algorithm=hashes.SHA512(), length=length, salt=salt, info=info).derive(secret)


class ControlCipher:
    """Encrypted control channel after pairing, from the receiver side."""

    def __init__(self, shared_secret, server=True):
        write = hkdf(shared_secret, b"Control-Salt", b"Control-Write-Encryption-Key")
        read = hkdf(shared_secret, b"Control-Salt", b"Control-Read-Encryption-Key")
        # Client writes with the Write key; receiver reads with it
        self.rx = ChaCha20Poly1305(write if server else read)
        self.tx = ChaCha20Poly1305(read if server else write)
        self.rx_n = self.tx_n = 0
        self.buf = b""

    @staticmethod
    def _nonce(n):
        return b"\x00" * 4 + n.to_bytes(8, "little")

    def encrypt(self, data):
        out = bytearray()
        for i in range(0, len(data), 1024):
            block = data[i:i + 1024]
            aad = len(block).to_bytes(2, "little")
            out += aad + self.tx.encrypt(self._nonce(self.tx_n), block, aad)
            self.tx_n += 1
        return bytes(out)

    def feed(self, data):
        """Append received bytes and return decrypted plaintext; bad frames raise InvalidTag."""
        self.buf += data
        plain = bytearray()
        while len(self.buf) >= 2:
            n = int.from_bytes(self.buf[:2], "little")
            if len(self.buf) < 2 + n + 16:
                break
            aad, ct = self.buf[:2], self.buf[2:2 + n + 16]
            self.buf = self.buf[2 + n + 16:]
            plain += self.rx.decrypt(self._nonce(self.rx_n), ct, aad)
            self.rx_n += 1
        return bytes(plain)


# ---------------------------------------------------------------- Ablauf

class TransientPairing:
    """State machine for POST /pair-setup (M1-M4). handle() returns (TLV8 reply, text).
    After
    erfolgreichem M4 ist `secret` gesetzt."""

    def __init__(self, pin=TRANSIENT_PIN):
        self.pin = pin
        self.srp = None
        self.secret = None

    def handle(self, body):
        d = tlv_decode(body)
        state = d.get(T_STATE, b"\x00")[0]
        if state == 1:
            flags = int.from_bytes(d.get(T_FLAGS, b"\x00"), "little")
            method = d.get(T_METHOD, b"\x00")[0]
            self.srp = SrpServer(self.pin)
            text = f"M1 (method {method}, Flags 0x{flags:x}{', transient' if flags & FLAG_TRANSIENT else ''}) -> M2"
            return tlv_encode((T_STATE, 2), (T_SALT, self.srp.salt), (T_PUBKEY, self.srp.public)), text
        if state == 3 and self.srp:
            m2 = self.srp.verify(d.get(T_PUBKEY, b""), d.get(T_PROOF, b""))
            if m2 is None:
                return tlv_encode((T_STATE, 4), (T_ERROR, ERR_AUTH)), "M3 -> M4 error (invalid client proof)"
            self.secret = self.srp.K
            return tlv_encode((T_STATE, 4), (T_PROOF, m2)), "M3 -> M4 (valid proof, encrypted channel follows)"
        return tlv_encode((T_STATE, state + 1 if state else 2), (T_ERROR, ERR_AUTH)), f"unexpected state {state}"


# ---------------------------------------------------------------- Connection

def split_request(data):
    """Extract a complete RTSP/HTTP request as (head, body, rest), or return None."""
    if b"\r\n\r\n" not in data:
        return None
    head, rest = data.split(b"\r\n\r\n", 1)
    n = 0
    for line in head.split(b"\r\n")[1:]:
        k, _, v = line.partition(b":")
        if k.strip().lower() == b"content-length":
            n = int(v.strip() or 0)
    if len(rest) < n:
        return None
    return head.decode("latin1"), rest[:n], rest[n:]


def response(head, body=b"", ctype="application/octet-stream"):
    """Respond using the request protocol and its CSeq when present."""
    first = head.split("\r\n", 1)[0]
    proto = "RTSP/1.0" if first.endswith("RTSP/1.0") else "HTTP/1.1"
    cseq = next((l.split(":", 1)[1].strip() for l in head.split("\r\n")[1:]
                 if l.lower().startswith("cseq:")), None)
    lines = [f"{proto} 200 OK", f"Content-Length: {len(body)}"]
    if body:
        lines.append(f"Content-Type: {ctype}")
    if cseq is not None:
        lines.append(f"CSeq: {cseq}")
    lines.append("Server: AirTunes/210.81")
    return ("\r\n".join(lines) + "\r\n\r\n").encode() + body


def serve(conn, report, wait_s=10.0, max_requests=8):
    """Handle transient pair-setup and report subsequent decrypted requests.

    report(kind, text, raw) receives plain, pair, encrypted, error, or closed.
    Requests after pairing are observed but left unanswered. Return first lines.
    """
    import socket
    import time
    from cryptography.exceptions import InvalidTag
    pairing = TransientPairing()
    cipher = None
    buf = b""
    firsts = []
    end = time.time() + wait_s
    conn.settimeout(0.5)
    while time.time() < end and len(firsts) < max_requests:
        try:
            chunk = conn.recv(65536)
        except socket.timeout:
            continue
        except OSError as e:
            report("error", f"receive: {e}", b"")
            break
        if not chunk:
            report("closed", "peer closed", b"")
            break
        if cipher:
            try:
                buf += cipher.feed(chunk)
            except InvalidTag:
                report("error", "decryption failed (invalid key or frame)", chunk[:64])
                break
        else:
            buf += chunk
        while True:
            req = split_request(buf)
            if not req:
                break
            head, body, buf = req
            first = head.split("\r\n", 1)[0]
            firsts.append(first)
            if cipher:
                report("encrypted", first, head.encode("latin1") + b"\r\n\r\n" + body)
                end = max(end, time.time() + 3)
                continue
            report("plain", first, head.encode("latin1") + b"\r\n\r\n" + body)
            if " /pair-setup " in first:
                answer, text = pairing.handle(body)
                conn.sendall(response(head, answer))
                report("pair", text, answer[:8])
                if pairing.secret:
                    cipher = ControlCipher(pairing.secret)
                    if buf:  # already received bytes belong to the encrypted channel
                        pending, buf = buf, b""
                        buf = cipher.feed(pending)
                end = time.time() + wait_s
            else:
                report("error", "unpaired plaintext request left unanswered", b"")
    return firsts
