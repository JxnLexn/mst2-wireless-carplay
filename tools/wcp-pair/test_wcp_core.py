"""Host checks for the C pairing core against srptools and ap_pair.py.

Build the host library first. Set WCP_CORE_HOST_LIB if its output is outside
the default build directory. The test uses synthetic random values and
performs no vehicle operation.
"""
import binascii
import ctypes
import hashlib
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import ap_pair  # noqa: E402

from cryptography.hazmat.primitives import hashes  # noqa: E402
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305  # noqa: E402
from cryptography.hazmat.primitives.kdf.hkdf import HKDF  # noqa: E402
from srptools import SRPClientSession, SRPContext  # noqa: E402
from srptools.constants import PRIME_3072, PRIME_3072_GEN  # noqa: E402

lib = ctypes.CDLL(os.environ.get("WCP_CORE_HOST_LIB", str(HERE / "build" / "host" / "libwcp_core.dylib")))

CONTINUE, DONE, REJECT, INVALID = 0, 1, 2, -1


class Pair(ctypes.Structure):
    _fields_ = [("state", ctypes.c_int), ("salt", ctypes.c_uint8 * 16), ("b", ctypes.c_uint8 * 32),
                ("B", ctypes.c_uint8 * 384), ("v", ctypes.c_uint8 * 384), ("secret", ctypes.c_uint8 * 64),
                ("flags", ctypes.c_uint32)]


class Chan(ctypes.Structure):
    _fields_ = [("rx_key", ctypes.c_uint8 * 32), ("tx_key", ctypes.c_uint8 * 32),
                ("rx_n", ctypes.c_uint64), ("tx_n", ctypes.c_uint64)]


RANDFN = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t)
lib.wcp_set_rand.argtypes = [RANDFN]
lib.wcp_pair_handle.argtypes = [ctypes.POINTER(Pair), ctypes.c_char_p, ctypes.c_size_t,
                                ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
lib.wcp_chan_init.argtypes = [ctypes.POINTER(Chan), ctypes.c_char_p]
lib.wcp_chan_sealed_size.restype = ctypes.c_size_t
lib.wcp_chan_sealed_size.argtypes = [ctypes.c_size_t]
lib.wcp_chan_seal.restype = ctypes.c_size_t
lib.wcp_chan_seal.argtypes = [ctypes.POINTER(Chan), ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p]
lib.wcp_chan_open.argtypes = [ctypes.POINTER(Chan), ctypes.c_char_p, ctypes.c_size_t,
                              ctypes.POINTER(ctypes.c_size_t), ctypes.c_char_p, ctypes.c_size_t,
                              ctypes.POINTER(ctypes.c_size_t)]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print(f"FAIL {name} {info}")


def tlv(*items):
    out = b""
    for t, v in items:
        v = bytes([v]) if isinstance(v, int) else v
        for i in range(0, max(len(v), 1), 255):
            c = v[i:i + 255]
            out += bytes([t, len(c)]) + c
    return out


def handle(p, body):
    out = ctypes.create_string_buffer(512)
    n = ctypes.c_size_t()
    r = lib.wcp_pair_handle(ctypes.byref(p), body, len(body), out, 512, ctypes.byref(n))
    return r, out.raw[:n.value]


def new_pair():
    p = Pair()
    lib.wcp_pair_init(ctypes.byref(p))
    return p


def srp_client(pin="3939"):
    ctx = SRPContext("Pair-Setup", pin, prime=PRIME_3072, generator=PRIME_3072_GEN, hash_func=hashlib.sha512)
    return ctx


def pairing_with_srptools(pin="3939", tamper=False):
    p = new_pair()
    r, m2 = handle(p, tlv((0, 0), (6, 1), (19, 0x10)))
    if r != CONTINUE:
        return r, None, None, p
    d = ap_pair.tlv_decode(m2)
    sess = SRPClientSession(srp_client(pin))
    sess.process(d[3].hex(), d[2].hex())
    a = binascii.unhexlify(sess.public)
    proof = bytearray(binascii.unhexlify(sess.key_proof))
    if tamper:
        proof[0] ^= 1
    r, m4 = handle(p, tlv((6, 3), (3, a), (4, bytes(proof))))
    return r, ap_pair.tlv_decode(m4), sess, p


# ------------------------------------------------------------ Pairing against srptools

for i in range(12):
    r, m4, sess, p = pairing_with_srptools()
    check(f"srptools #{i} result", r == DONE, r)
    check(f"srptools #{i} M4 state", m4.get(6) == b"\x04")
    check(f"srptools #{i} server proof", sess.verify_proof(binascii.hexlify(m4[4])))
    check(f"srptools #{i} secret", bytes(p.secret) == binascii.unhexlify(sess.key))
    check(f"srptools #{i} b cleared", bytes(p.b) == b"\0" * 32)
    check(f"srptools #{i} Flags", p.flags == 0x10, hex(p.flags))

r, m4, sess, p = pairing_with_srptools(tamper=True)
check("invalid proof -> REJECT", r == REJECT, r)
check("invalid proof -> error 2", m4.get(7) == b"\x02" and 4 not in m4, m4)
check("invalid proof -> no secret", bytes(p.secret) == b"\0" * 64)

r, m4, sess, p = pairing_with_srptools(pin="1234")
check("wrong code -> REJECT", r == REJECT, r)

# ------------------------------------------------------------ Byte equality with ap_pair

for i in range(8):
    salt = bytes([0x80 | i]) + os.urandom(15)
    bval = os.urandom(32)
    feed = [salt, bval]

    @RANDFN
    def fixed(buf, n, feed=feed):
        data = feed.pop(0)
        assert len(data) == n, (len(data), n)
        ctypes.memmove(buf, data, n)
        return 0

    lib.wcp_set_rand(fixed)
    ref = ap_pair.SrpServer(salt=salt, b=int.from_bytes(bval, "big"))
    if ref.B.bit_length() <= 3064:
        lib.wcp_set_rand(RANDFN(0))
        continue
    p = new_pair()
    r, m2 = handle(p, tlv((0, 0), (6, 1), (19, 0x10)))
    lib.wcp_set_rand(RANDFN(0))
    d = ap_pair.tlv_decode(m2)
    check(f"ap_pair #{i} Salt", d[2] == salt)
    check(f"ap_pair #{i} B", d[3] == ap_pair._b(ref.B))
    sess = SRPClientSession(srp_client())
    sess.process(d[3].hex(), d[2].hex())
    a = binascii.unhexlify(sess.public)
    proof = binascii.unhexlify(sess.key_proof)
    m2_ref = ref.verify(a, proof)
    r, m4 = handle(p, tlv((6, 3), (3, a), (4, proof)))
    m4 = ap_pair.tlv_decode(m4)
    check(f"ap_pair #{i} M2 matches", m2_ref is not None and m4.get(4) == m2_ref)
    check(f"ap_pair #{i} K matches", bytes(p.secret) == ref.K)

# Response TLV matches ap_pair.tlv_encode byte for byte
p = new_pair()
r, m2 = handle(p, tlv((0, 0), (6, 1), (19, 0x10)))
check("M2-TLV matches ap_pair", m2 == ap_pair.tlv_encode((6, 2), (2, bytes(p.salt)), (3, bytes(p.B))))
check("M2-TLV length", len(m2) == 3 + 18 + (2 + 255) + (2 + 129), len(m2))

# ------------------------------------------------------------ states and invalid inputs

p = new_pair()
r, out = handle(p, tlv((6, 3), (3, b"\x01" * 384), (4, b"\x00" * 64)))
check("M3 without M1 -> REJECT", r == REJECT and ap_pair.tlv_decode(out).get(7) == b"\x02", r)
r, out = handle(new_pair(), b"\x06")
check("TLV truncated -> INVALID", r == INVALID and out == b"", r)
r, out = handle(new_pair(), b"")
check("empty -> INVALID", r == INVALID, r)
r, out = handle(new_pair(), tlv((6, 1)) + b"\x00\x05ab")
check("TLV trailing bytes -> INVALID", r == INVALID, r)
r, out = handle(new_pair(), tlv((6, 1), (19, 0x10), (6, 1)))
check("state duplicate -> INVALID", r == INVALID, r)
p = new_pair()
handle(p, tlv((0, 0), (6, 1), (19, 0x10)))
r, out = handle(p, tlv((6, 3), (3, b"\x00" * 384), (4, b"\x00" * 64)))
check("A = 0 -> REJECT", r == REJECT, r)
p = new_pair()
handle(p, tlv((0, 0), (6, 1), (19, 0x10)))
r, out = handle(p, tlv((6, 3), (3, ap_pair._pad(ap_pair.N_3072)), (4, b"\x00" * 64)))
check("A = N -> REJECT", r == REJECT, r)
p = new_pair()
handle(p, tlv((0, 0), (6, 1), (19, 0x10)))
r, out = handle(p, tlv((6, 3), (3, b"\x01" * 385), (4, b"\x00" * 64)))
check("A too long -> REJECT", r == REJECT, r)

# ------------------------------------------------------------ Channel


def chan(secret):
    c = Chan()
    lib.wcp_chan_init(ctypes.byref(c), secret)
    return c


def seal(c, data):
    out = ctypes.create_string_buffer(lib.wcp_chan_sealed_size(len(data)) or 1)
    n = lib.wcp_chan_seal(ctypes.byref(c), data, len(data), out)
    return out.raw[:n]


def open_(c, data, cap=1 << 16):
    used, made = ctypes.c_size_t(), ctypes.c_size_t()
    out = ctypes.create_string_buffer(cap or 1)
    r = lib.wcp_chan_open(ctypes.byref(c), data, len(data), ctypes.byref(used), out, cap, ctypes.byref(made))
    return r, used.value, out.raw[:made.value]


secret = os.urandom(64)


def hk(info):
    return HKDF(algorithm=hashes.SHA512(), length=32, salt=b"Control-Salt", info=info).derive(secret)


c = chan(secret)
check("rx = Write key", bytes(c.rx_key) == hk(b"Control-Write-Encryption-Key"))
check("tx = Read key", bytes(c.tx_key) == hk(b"Control-Read-Encryption-Key"))

# receiver to client: ap_pair in client mode must decrypt
iphone = ap_pair.ControlCipher(secret, server=False)
for size in (0, 1, 1023, 1024, 1025, 2048, 5000):
    msg = os.urandom(size)
    ct = seal(c, msg)
    check(f"seal {size} length", len(ct) == lib.wcp_chan_sealed_size(size))
    check(f"seal {size} readable", iphone.feed(ct) == msg)

# client to receiver: ap_pair encrypts and C decrypts, including fragments
c = chan(secret)
iphone = ap_pair.ControlCipher(secret, server=False)
msgs = [os.urandom(n) for n in (10, 1024, 3000, 1, 777)]
stream = b"".join(iphone.encrypt(m) for m in msgs)
whole = b"".join(msgs)
got, rest = b"", b""
for i in range(0, len(stream), 97):
    rest += stream[i:i + 97]
    r, used, plain = open_(c, rest)
    check(f"open chunk {i} ok", r == 0, r)
    got += plain
    rest = rest[used:]
check("open all fragmented frames", got == whole and rest == b"")

# all at once
c = chan(secret)
r, used, plain = open_(c, stream)
check("open am chunk", r == 0 and used == len(stream) and plain == whole)

# output buffer too small: first frame cannot fit; consume nothing
c = chan(secret)
r, used, plain = open_(c, stream, cap=5)
check("open output too small -> -2", r == -2 and used == 0 and plain == b"", (r, used))
r, used, plain = open_(c, stream, cap=1100)  # 10 + 1024 fits; the 3000-byte frame does not
check("open partial", r == 0 and plain == msgs[0] + msgs[1], (r, len(plain)))
r2, used2, plain2 = open_(c, stream[used:])
check("open remainder afterward", r2 == 0 and plain2 == b"".join(msgs[2:]))

# tampered
c = chan(secret)
bad = bytearray(stream)
bad[5] ^= 0x40
r, used, plain = open_(c, bytes(bad))
check("open tampered -> -1", r == -1 and plain == b"", r)
c = chan(secret)
r, used, plain = open_(c, b"\x01\x04" + b"\x00" * 1100)
check("open length > 1024 -> -1", r == -1, r)
c = chan(secret)
r, used, plain = open_(c, stream[:1])
check("open 1 Byte -> nothing", r == 0 and used == 0 and plain == b"")

# wrong direction must not decrypt
c = chan(secret)
r, used, plain = open_(chan(secret), seal(c, b"hallo"))
check("wrong direction not readable", r == -1, r)

# Nonce increments per frame
c = chan(secret)
seal(c, b"x" * 3000)
check("tx-counter 3 frames", c.tx_n == 3, c.tx_n)

print(f"{ok}/{ok + fail} checks passed")
sys.exit(1 if fail else 0)
