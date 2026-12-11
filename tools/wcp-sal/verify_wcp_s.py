#!/usr/bin/env python3
"""T4: verify the historical Phase S build against a user-supplied P0254T SAL.

Checks ELF layout, imports, original instruction words, hook stubs,
and guard, queue, and path addresses. Requires capstone and llvm-readelf.
"""
import argparse
import hashlib
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

from capstone import CS_ARCH_ARM, CS_MODE_ARM, Cs

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SO = HERE / "build/qnx/wcp_s.so"
SRC = HERE / "wcp_qnx.c"
SAL_SHA = "78271b95bec5962b2ec62f0f410862b845fe133f1afd33102ac00b9d6ba2eec0"
READELF = os.environ.get("LLVM_READELF", "/opt/homebrew/opt/llvm/bin/llvm-readelf")
ALLOWED = {
    "__aeabi_uidiv", "__get_errno_ptr", "_cmdname", "access", "clock_gettime", "dlsym", "mmap64",
    "mprotect", "msync", "open", "read", "write", "unsetenv", "memcpy", "memset",
    "pthread_cond_broadcast", "pthread_cond_init", "pthread_cond_timedwait",
    "pthread_create", "pthread_detach", "pthread_mutex_init", "pthread_mutex_lock",
    "pthread_mutex_unlock",
}

ok = fail = 0


def check(cond, msg):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print("FAIL:", msg)


def readelf(*args):
    return subprocess.run([READELF, *args], capture_output=True, text=True, check=True).stdout


def segments(data):
    phoff, = struct.unpack_from("<I", data, 28)
    phentsize, phnum = struct.unpack_from("<HH", data, 42)
    segs = []
    for i in range(phnum):
        t, off, va, pa, fs, ms, fl, al = struct.unpack_from("<8I", data, phoff + i * phentsize)
        segs.append((t, off, va, fs, ms, fl))
    return segs


def main():
    parser = argparse.ArgumentParser(description="Verify the locally built SAL prototype against a user-supplied P0254T binary")
    parser.add_argument("--sal", type=Path, required=True, help="path to your original P0254T sal.main")
    parser.add_argument("--sdp", type=Path, help="path to your QNX 6.5 armle-v7/lib directory")
    parser.add_argument("--mib-libc", type=Path, help="optional path to your own MIB libc.so.3")
    args = parser.parse_args()
    sdp = args.sdp
    sal_path = args.sal
    if not sal_path.is_file():
        parser.error("--sal must name a readable local file")
    sal = sal_path.read_bytes()
    check(hashlib.sha256(sal).hexdigest() == SAL_SHA, "sal.main is not the expected P0254T build")
    base = 0x100000
    ssegs = [s for s in segments(sal) if s[0] == 1]
    text = next(s for s in ssegs if s[5] & 1)
    data = next(s for s in ssegs if s[5] & 2)

    def w(a):
        return struct.unpack_from("<I", sal, a - base)[0]

    # --- source address table ---
    src = SRC.read_text()
    defs = {m[0]: int(m[1], 16) for m in re.findall(r"#define (\w+)\s+0x([0-9a-f]+)u", src)}
    body = src[src.index("static const u32 SITES"):]
    body = body[:body.index("};")]
    rows = re.findall(r"\{\s*([^{}]*)\}", body.split("=", 1)[1].strip()[1:])
    sites = []
    for r in rows:
        parts = [p.strip() for p in r.split(",")]
        expr = re.sub(r"(0x[0-9a-f]+)u", r"\1", parts[0])
        check(re.fullmatch(r"[A-Z_0-9]+( \+ 0x[0-9a-f]+)?|0x[0-9a-f]+", expr) is not None, f"expression {expr}")
        addr = eval(expr, {"__builtins__": {}}, defs)   # names and numbers only
        words = [int(p.rstrip("u"), 16) if p.startswith("0x") else int(p) for p in parts[1:]]
        sites.append((addr, words))
    check(len(sites) == 12, f"SITES has {len(sites)} rows")
    for addr, words in sites:
        for k, val in enumerate(words):
            if k and not val:
                continue
            got = w(addr + 4 * k)
            check(got == val, f"{addr + 4 * k:#x}: source {val:#x}, sal.main {got:#x}")

    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    hooks = {"R": defs["A_R"], "G": defs["A_G"], "A": defs["A_A"]}
    for n, a in hooks.items():
        check(text[2] <= a and a + 8 <= text[2] + text[4], f"{n}: not im Textsegment")
        for ins in md.disasm(sal[a - base:a - base + 8], a):
            # A relocated push saves a different PC value in the APCS frame
            pushpc = ins.mnemonic == "push" and ins.op_str.endswith("lr, pc}")
            check(pushpc or "pc" not in ins.op_str, f"{n}: displaced PC-relative instruction: {ins.mnemonic} {ins.op_str}")
            if pushpc:
                # The epilogue uses the LR slot for the return address
                nregs = ins.op_str.count(",") + 1
                end = a + 0x400
                bad = []
                for j in md.disasm(sal[a - base:end - base], a):
                    if j.address > a + 8 and j.op_str.startswith("{r") and j.mnemonic == "push":
                        break
                    if j.mnemonic in ("ldm", "pop") and j.op_str.endswith("pc}"):
                        if not (j.op_str.startswith("sp, {") and j.op_str.count(",") == nregs - 1):
                            bad.append(f"{j.address:#x} {j.mnemonic} {j.op_str}")
                check(not bad, f"{n}: unexpected epilogue: {bad}")
        page = a & ~0xFFF
        check(text[2] <= page and page + 0x1000 <= text[2] + text[4], f"{n}: Seite {page:#x} not ganz Text")

    # No branches or literal references to the second displaced word
    targets = {a + 4 for a in hooks.values()}
    hits = []
    tstart, tend = text[2], text[2] + text[4]
    for off in range(0, tend - tstart, 4):
        val = struct.unpack_from("<I", sal, tstart - base + off)[0]
        cond = val >> 28
        if cond != 0xF and (val >> 25) & 7 == 5:          # B/BL
            imm = val & 0xFFFFFF
            if imm & 0x800000:
                imm -= 1 << 24
            dst = tstart + off + 8 + imm * 4
            if dst in targets:
                hits.append(tstart + off)
        if val in targets:
            hits.append(tstart + off)
    check(not hits, f"references to displaced words: {[hex(h) for h in hits]}")

    for name in ("V_CPS_G", "V_CPS_Q", "V_CS_G", "V_CS_Q", "V_IAP2PATH"):
        a = defs[name]
        check(data[2] <= a < data[2] + data[4], f"{name} {a:#x} not im RW-Segment")

    # --- library ---
    so = SO.read_bytes()
    check(so[:4] == b"\x7fELF" and so[4] == 1 and so[5] == 1, "no ELF32 LE")
    etype, mach = struct.unpack_from("<HH", so, 16)
    flags, = struct.unpack_from("<I", so, 36)
    check(etype == 3 and mach == 40 and flags == 0x5000002, f"ELF header {etype} {mach} {flags:#x}")
    types = [s[0] for s in segments(so)]
    check(types.count(1) == 2 and 2 in types and set(types) <= {1, 2, 0x70000001},
          f"program headers {types}")
    loads = [s for s in segments(so) if s[0] == 1]
    check(loads[0][5] == 5 and loads[1][5] == 6, "LOAD-Rechte not RX/RW")

    dyn = readelf("-d", str(SO))
    needed = re.findall(r"\(NEEDED\)\s+Shared library: \[(.*?)\]", dyn)
    check(needed == ["libc.so.3"], f"NEEDED {needed}")
    check("TEXTREL" not in dyn and "SYMBOLIC" not in dyn, "TEXTREL or SYMBOLIC")
    check("GNU_HASH" not in dyn and "(HASH)" in dyn, "hash table")

    syms = readelf("--dyn-syms", str(SO)).splitlines()
    imports, exp = set(), set()
    for line in syms:
        p = line.split()
        if len(p) >= 8 and p[0].endswith(":"):
            if p[6] == "UND" and p[7]:
                imports.add(p[7])
            elif p[4] in ("GLOBAL", "WEAK"):
                exp.add(p[7])
    check(exp == {"accept", "close"}, f"exports {sorted(exp)}")
    check(imports <= ALLOWED, f"unexpected imports {sorted(imports - ALLOWED)}")
    if sdp:
        libc = readelf("--dyn-syms", str(sdp / "libc.so.3"))
        have = {re.sub(r"@.*", "", p.split()[7]) for p in libc.splitlines()
                if len(p.split()) >= 8 and p.split()[0].endswith(":") and p.split()[6] != "UND"}
        check(imports <= have, f"missing from SDP libc: {sorted(imports - have)}")
        sock = readelf("--dyn-syms", str(sdp / "libsocket.so.3"))
        for f in ("accept", "getsockname", "shutdown", "if_nametoindex"):
            check(re.search(rf"\s{f}(@|$)", sock, re.M) is not None, f"libsocket without {f}")
    else:
        print("Note: SDP libc not supplied; import comparison skipped")
    # libc vom MIB (gesichert im lokalen Upstream-Arbeitsbereich, not im Repo)
    mib = args.mib_libc
    if mib:
        r = subprocess.run([READELF, "--dyn-syms", str(mib)], capture_output=True, text=True)
        have = {re.sub(r"@.*", "", p.split()[7]) for p in r.stdout.splitlines()
                if len(p.split()) >= 8 and p.split()[0].endswith(":") and p.split()[6] != "UND"}
        check(imports <= have, f"missing from MIB libc: {sorted(imports - have)}")
    else:
        print("Note: MIB libc not supplied; import comparison skipped")

    # Stubs
    tab = readelf("-s", str(SO))
    for n in "RGA":
        m = re.search(rf"^\s*\d+:\s+([0-9a-f]+)\s+\d+\s+FUNC\s+\w+\s+\w+\s+\d+\s+wcp_stub_{n}$", tab, re.M)
        check(m is not None, f"wcp_stub_{n} missing")
        if not m:
            continue
        va = int(m.group(1), 16)
        sec = next(s for s in loads if s[2] <= va < s[2] + s[3])
        off = sec[1] + va - sec[2]
        ins = [(i.mnemonic, i.op_str) for i in Cs(CS_ARCH_ARM, CS_MODE_ARM).disasm(so[off:off + 20], va)]
        pat = [("push", "{r0, r1, r2, r3, ip, lr}"), ("bl", None), ("str", "r0, [sp, #0x10]"),
               ("pop", "{r0, r1, r2, r3, ip, lr}"), ("bx", "ip")]
        good = len(ins) == 5 and all(a[0] == b[0] and (b[1] is None or a[1] == b[1]) for a, b in zip(ins, pat))
        check(good, f"wcp_stub_{n}: {ins}")

    print(f"T4: {ok} of {ok + fail} passed")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
