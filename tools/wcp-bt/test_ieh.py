#!/usr/bin/env python3
"""Offline SH-2A pre-handler test using Capstone and a simulated module.

Checks assembled instructions, call targets, memory writes, frame extension,
rejection cases, preserved registers, and the final jump to the stock handler.
This is a model test, not evidence of execution on the module.
"""
import re
import struct
import sys
from pathlib import Path

import capstone

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ieh  # noqa: E402
from sh2a import Cpu, EmuStop, Mem  # noqa: E402

fails = []


def case(name, cond):
    print(("ok      " if cond else "FAIL  ") + name)
    if not cond:
        fails.append(name)


IE = ieh.apple_ie(bytes.fromhex("021122334455"), b"Example-AP", b"Lab", b"TestReceiver001")
BLOB, LISTING, L = ieh.build(IE)
BASE = ieh.BASE


def norm(s):
    return re.sub(r"\s+", " ", s.strip())


# ---- 1. Encoding versus Capstone ----
md = capstone.Cs(capstone.CS_ARCH_SH, capstone.CS_MODE_BIG_ENDIAN | capstone.CS_MODE_SH2A)
code_end = L["l_orig"] - BASE
# Capstone 5 renders some displacements and PC-relative targets differently; compare raw text first,
# then normalize known renderings.
got = [(i.address, norm(f"{i.mnemonic} {i.op_str}")) for i in md.disasm(BLOB[:code_end], BASE)]
want = [(pc, norm(t)) for pc, t in LISTING]


def canon(t):
    t = t.replace("@(0,", "@(0,")
    t = re.sub(r"0x0*([0-9a-f]+)", lambda m: "0x" + m.group(1), t)
    return t


mism = [(hex(a), g, w) for (a, g), (b, w) in zip(got, want) if a != b or canon(g) != canon(w)]
case(f"capstone: {len(got)} instructions decoded, matching assembler list ({len(want)})",
     len(got) == len(want) and not mism)
if mism:
    for m in mism[:8]:
        print("        ", m)
case("Code ends before literal pool; final instruction is nop after jmp",
     want[-1][1] == "nop" and want[-2][1] == "jmp @r0" and want[-1][0] + 2 <= L["l_orig"])
lit = struct.unpack(">III", BLOB[L["l_orig"] - BASE:L["l_orig"] - BASE + 12])
case("Literals: stock handler 0x1c11d3d8, allocate 0x1c10ffbc, free 0x1c1100b0",
     lit == (0x1c11d3d8, 0x1c10ffbc, 0x1c1100b0))
mg = struct.unpack(">II", BLOB[L["magic"] - BASE:L["magic"] - BASE + 8])
cnt0 = struct.unpack(">6I", BLOB[L["cnt"] - BASE:L["cnt"] - BASE + 24])
case("WCPI magic, version 1, six zero counters", mg == (0x57435049, 1) and cnt0 == (0,) * 6)
case("IE at end, 71 bytes, Apple OUI, only padding afterwards",
     BLOB[L["ie"] - BASE:L["ie"] - BASE + 71] == IE and IE[:6] == bytes.fromhex("dd4500a04000")
     and set(BLOB[L["ie"] - BASE + 71:]) <= {0} and len(BLOB) % 4 == 0)
case(f"Size {len(BLOB)} bytes, fits in 0x3c126000–0x3c127000", len(BLOB) <= 0x1000)

# ---- 2. Branches and accesses ----
texts = [t for _, t in want]
calls = [t for t in texts if t.startswith(("jsr", "jmp", "rts", "bsr", "braf", "bsrf", "jsr/n", "rts/n"))]
case("indirect branches only jsr @r0 (allocate/free) and one jmp @r0 (stock)",
     calls.count("jmp @r0") == 1 and set(calls) == {"jsr @r0", "jmp @r0"} and calls.count("jsr @r0") == 4)
pcrel = [t for t in texts if t.startswith(("mov.l 0x", "mov.w 0x", "mova 0x"))]
lab = {L["l_orig"], L["l_alloc"], L["l_free"], L["cnt"], L["ie"]}
case("PC-relative targets only literal pool, counters, and IE",
     all(int(t.split()[1].split(",")[0], 16) in lab | {L["l_free"] + 4} for t in pcrel))
case("no instructions outside allowed set (no ldc/stc/trapa/sleep/movi20/cache)",
     not any(t.split()[0] in ("ldc", "stc", "trapa", "sleep", "movi20", "movi20s", "ldc.l", "stc.l", "rte",
                              "icbi", "ocbi", "ocbp", "ocbwb", "pref", "synco") for t in texts))

# ---- 3. Logic in emulator ----
INST, MSG, SIG, D1, D2, HEAP, STACK = 0x1c0a0000, 0x1c0a0100, 0x1c0a0200, 0x1c0a1000, 0x1c0a2000, 0x1c0b0000, 0x1c050000
RET = 0x1c111760
SENT = {8: 0x88888888, 9: 0x99999999, 10: 0xaaaaaaa0, 11: 0xbbbbbbbb, 12: 0xcccccccc, 13: 0xdddddddd, 14: 0xeeeeeeee}


def frame(fc, n, tail=b""):
    body = bytes((i * 7 + 3) & 0xFF for i in range(n - 1 - len(tail)))
    return bytes([fc]) + body + tail


def run(sig_id=0x0318, f1=None, f2=None, siglen=22, sig_l1=None, sig_l2=None, msg_null=False,
        alloc_fail=False, cnt_start=None):
    mem = Mem()
    mem.load(BASE, BLOB)
    if cnt_start:
        mem.load(L["cnt"], struct.pack(">6I", *cnt_start))
    mem.load(STACK, bytes(0x1000))
    mem.load(INST, struct.pack(">I", 0 if msg_null else MSG) + bytes(76))
    f1, f2 = f1 or b"", f2 or b""
    sig = bytearray(siglen)
    sig[0:2] = struct.pack("<H", sig_id)
    if siglen >= 14:
        sig[8:10] = struct.pack("<H", len(f1) if sig_l1 is None else sig_l1)
        sig[12:14] = struct.pack("<H", len(f2) if sig_l2 is None else sig_l2)
    msg = bytearray(40)
    struct.pack_into(">HHI", msg, 0, 1, 0x0401, 0)
    struct.pack_into(">H", msg, 12, siglen)
    struct.pack_into(">I", msg, 16, SIG)
    struct.pack_into(">H", msg, 20, len(f1))
    struct.pack_into(">I", msg, 24, D1 if f1 else 0)
    struct.pack_into(">H", msg, 28, len(f2))
    struct.pack_into(">I", msg, 32, D2 if f2 else 0)
    mem.load(MSG, bytes(msg))
    mem.load(SIG, bytes(sig))
    mem.load(D1, f1 or b"\0")
    mem.load(D2, f2 or b"\0")
    mem.load(HEAP, b"\xa5" * 0x4000)
    cpu = Cpu(mem)
    st = {"alloc": [], "free": [], "end": None, "heap": HEAP}

    def junk(c):
        for k in range(0, 8):
            c.r[k] = 0x5a5a0000 | k
        c.t = 1

    def alloc(c):
        size = c.r[4]
        st["alloc"].append(size)
        p = 0 if alloc_fail else st["heap"]
        st["heap"] += (size + 15) & ~15
        junk(c)
        c.r[0] = p

    def free(c):
        st["free"].append(c.r[4])
        junk(c)

    def orig(c):
        st["end"] = (list(c.r), c.pr)
        return "stop"

    cpu.stubs = {ieh.ALLOC: alloc, ieh.FREE: free, ieh.ORIG: orig}
    for k, v in SENT.items():
        cpu.r[k] = v
    for k in (0, 1, 2, 3, 5, 6, 7):
        cpu.r[k] = 0x11110000 | k
    cpu.r[4] = INST
    cpu.r[15] = STACK + 0x800
    cpu.pr = RET
    cpu.pc = BASE
    err = None
    try:
        cpu.run()
    except EmuStop as e:
        err = str(e)
    m = mem.bytes(MSG, 40)
    res = {"err": err, "st": st, "mem": mem, "cpu": cpu,
           "msg": m, "sig": mem.bytes(SIG, siglen),
           "cnt": struct.unpack(">6I", mem.bytes(L["cnt"], 24)),
           "len1": struct.unpack_from(">H", m, 20)[0], "ptr1": struct.unpack_from(">I", m, 24)[0],
           "len2": struct.unpack_from(">H", m, 28)[0], "ptr2": struct.unpack_from(">I", m, 32)[0]}
    return res


def clean(r, name):
    """Gemeinsame Bedingungen jedes Durchlaufs."""
    ok = r["err"] is None and r["st"]["end"] is not None
    if ok:
        regs, pr = r["st"]["end"]
        ok = regs[4] == INST and pr == RET and regs[15] == STACK + 0x800 and all(regs[k] == v for k, v in SENT.items())
    allowed = set(range(STACK, STACK + 0x1000)) | set(range(L["cnt"] - 0x20000000, L["cnt"] - 0x20000000 + 24))
    allowed |= {MSG + o for o in (20, 21, 24, 25, 26, 27, 28, 29, 32, 33, 34, 35)}
    allowed |= {SIG + o for o in (8, 9, 12, 13)}
    allowed |= set(range(HEAP, r["st"]["heap"]))
    bad = [hex(a) for a, n in r["mem"].writes for b in range(a, a + n) if b not in allowed]
    case(f"{name}: final jump to stock with r4 = instance, PR and r8-r15 preserved; only allowed write targets",
         ok and not bad)
    if r["err"] or bad:
        print("        ", r["err"], bad[:4])


# 3a: different signal
r = run(sig_id=0x0110, f1=frame(0x08, 100))
clean(r, "different signal 0x0110")
case("different signal: message and signal unchanged, no allocation, calls counter only",
     r["len1"] == 100 and r["ptr1"] == D1 and not r["st"]["alloc"] and not r["st"]["free"] and r["cnt"] == (1, 0, 0, 0, 0, 0))

# 3b: FrameType 3, Beacon and Probe Response
b1, b2 = frame(0x80, 150), frame(0x50, 140)
r = run(f1=b1, f2=b2)
clean(r, "0x0318 FrameType 3")
p1, p2 = r["ptr1"], r["ptr2"]
mem = r["mem"]
case("FrameType 3: both frames in new buffers with length + 71",
     r["len1"] == 221 and r["len2"] == 211 and r["st"]["alloc"] == [221, 211] and p1 != D1 and p2 != D2
     and HEAP <= p1 < r["st"]["heap"] and HEAP <= p2 < r["st"]["heap"])
case("FrameType 3: contents = original frame + IE",
     mem.bytes(p1, 221) == b1 + IE and mem.bytes(p2, 211) == b2 + IE)
case("FrameType 3: DATAREF lengths updated (little endian), signal ID unchanged",
     r["sig"][8:10] == struct.pack("<H", 221) and r["sig"][12:14] == struct.pack("<H", 211) and r["sig"][:2] == b"\x18\x03")
case("FrameType 3: old buffers freed, nothing else", r["st"]["free"] == [D1, D2])
case("FrameType 3: old frames unchanged (read only)", mem.bytes(D1, 150) == b1 and mem.bytes(D2, 140) == b2)
case("FrameType 3: counters: calls 1, 0x0318 1, extended 2", r["cnt"] == (1, 1, 2, 0, 0, 0))

# 3c: FrameType 1 (beacon only)
r = run(f1=b1)
clean(r, "0x0318 FrameType 1")
case("FrameType 1: only Data1 extended, Data2 empty and uncounted",
     r["len1"] == 221 and r["len2"] == 0 and r["ptr2"] == 0 and r["st"]["free"] == [D1] and r["cnt"] == (1, 1, 1, 0, 0, 0))

# 3d: already has IE
r = run(f1=frame(0x80, 150 + 71, IE), f2=frame(0x50, 140 + 71, IE))
clean(r, "frame endet already has IE")
case("already has IE: unchanged, no allocation, counters schon_mit_ie 2",
     r["len1"] == 221 and r["ptr1"] == D1 and not r["st"]["alloc"] and not r["st"]["free"] and r["cnt"] == (1, 1, 0, 2, 0, 0))
almost = IE[:-1] + bytes([IE[-1] ^ 1])
r = run(f1=frame(0x80, 150 + 71, almost))
case("near match (last byte differs): extended", r["len1"] == 292 and r["cnt"][2] == 1)

# 3e: allocation fails
r = run(f1=b1, f2=b2, alloc_fail=True)
clean(r, "allocation fails")
case("allocation fails: message and signal unchanged, nothing freed, counters 2",
     r["len1"] == 150 and r["ptr1"] == D1 and r["len2"] == 140 and r["ptr2"] == D2 and not r["st"]["free"]
     and r["sig"][8:10] == struct.pack("<H", 150) and r["cnt"] == (1, 1, 0, 0, 2, 0))

# 3f: rejections
for name, kw in [("falsches Frame-Control", dict(f1=frame(0x40, 150), f2=frame(0x80, 140))),
                 ("DATAREF length differs", dict(f1=b1, f2=b2, sig_l1=149, sig_l2=0)),
                 ("zu kurz (35)", dict(f1=frame(0x80, 35), f2=frame(0x50, 20))),
                 ("zu lang (1025)", dict(f1=frame(0x80, 1025), f2=frame(0x50, 4000)))]:
    r = run(**kw)
    clean(r, name)
    case(f"{name}: unchanged, no allocation, counters abgewiesen 2",
         r["ptr1"] == D1 and r["ptr2"] == D2 and not r["st"]["alloc"] and not r["st"]["free"] and r["cnt"] == (1, 1, 0, 0, 0, 2))
r = run(f1=frame(0x80, 1024), f2=frame(0x50, 36))
case("bounds 1024 and 36: both extended",
     r["len1"] == 1095 and r["len2"] == 107 and r["cnt"] == (1, 1, 2, 0, 0, 0) and r["err"] is None)

# 3g: malformed message
r = run(msg_null=True)
clean(r, "null message pointer")
case("null message pointer: calls counted only", r["cnt"] == (1, 0, 0, 0, 0, 0) and not r["st"]["alloc"])
r = run(f1=b1, siglen=12)
clean(r, "signal length 12")
case("signal length below 14: unchanged", r["ptr1"] == D1 and r["cnt"] == (1, 0, 0, 0, 0, 0))

# 3h: counters persist across calls
r = run(f1=b1, f2=b2, cnt_start=(41, 3, 6, 1, 0, 2))
case("counters advance (41 -> 42 calls, 6 -> 8 extensions)", r["cnt"] == (42, 4, 8, 1, 0, 2))

print("TOTAL", "ok" if not fails else f"{len(fails)} Fehler")
sys.exit(1 if fails else 0)
