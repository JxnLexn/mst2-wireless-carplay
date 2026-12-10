#!/usr/bin/env python3
"""Offline SH-2A inspection of a user-supplied UGZZF X101A_D408 image.

Input is a raw binary extracted from the module's .mot image, loaded at
0x18010000. Requires Capstone 5 with SH-2A support. Keep the image and output
outside the public repository; disassembly may contain OEM code and private data.

  ugzzf_sh.py BIN dis  START END   Disassemble and resolve PC-relative literals
  ugzzf_sh.py BIN fsm  DESCRIPTOR  Print one CSR state-machine descriptor
  ugzzf_sh.py BIN refs ADDRESS     Find references to a 32-bit value
  ugzzf_sh.py BIN fsms             List named CSR state machines and events
  ugzzf_sh.py BIN hif              Heuristically map HIF commands to handlers
"""
import re
import struct
import sys

import capstone

BASE = 0x18010000


def main():
    d = open(sys.argv[1], "rb").read()
    cmd = sys.argv[2]

    def u32(a):
        return struct.unpack(">I", d[a - BASE:a - BASE + 4])[0]

    def cstr(a):
        if not BASE <= a < BASE + len(d):
            return None
        o = a - BASE
        e = d.find(b"\0", o, o + 80)
        s = d[o:e] if e > o else b""
        return s.decode("latin1") if len(s) >= 4 and all(32 <= c < 127 for c in s) else None

    if cmd == "refs":
        v = struct.pack(">I", int(sys.argv[3], 16))
        print(" ".join("%08x" % (BASE + i) for i in range(0, len(d) - 3, 2) if d[i:i + 4] == v))
    elif cmd == "fsm":
        # Descriptor: name pointer, process ID, state count (upper 16 bits), state table.
        # State table: for each state, event count (top byte) and event/handler pairs.
        desc = int(sys.argv[3], 16)
        name, n, st = u32(desc), u32(desc + 8) >> 16, u32(desc + 12)
        print(cstr(name), "states", n)
        for s in range(n):
            cnt, tab = u32(st + 8 * s) >> 24, u32(st + 8 * s + 4)
            ev = [(u32(tab + 8 * i), u32(tab + 8 * i + 4)) for i in range(cnt)]
            print("  %d:" % s, " ".join("%04x->%08x" % (e >> 16 if e > 0xffff else e, h) for e, h in ev))
    elif cmd == "fsms":
        for m in re.finditer(rb"CsrWifi[A-Za-z0-9]+\0", d):
            name, v = m.group()[:-1].decode(), struct.pack(">I", BASE + m.start())
            for i in range(0, len(d) - 15, 4):
                if d[i:i + 4] != v:
                    continue
                r = BASE + i
                n, st = u32(r + 8) >> 16, u32(r + 12)
                if not (0 < n < 64 and BASE <= st < BASE + len(d)):
                    continue
                evs = set()
                for s in range(n):
                    cnt, tab = u32(st + 8 * s) >> 24, u32(st + 8 * s + 4)
                    if BASE <= tab < BASE + len(d):
                        evs.update(u32(tab + 8 * k) for k in range(cnt))
                print("%-30s desk %08x pid %04x states %2d events %s" % (
                    name, r, u32(r + 4) & 0xffff, n, " ".join("%x" % e for e in sorted(evs))))
    elif cmd == "hif":
        # Group table: each entry has u16 opcode, u16 length (ffff = variable), u32 handler;
        # group terminates with ffff. The dispatcher (RAM code copied from 0x1838f1b8)
        # selects the group by the upper opcode byte.
        md = capstone.Cs(capstone.CS_ARCH_SH, capstone.CS_MODE_BIG_ENDIAN | capstone.CS_MODE_SH2A)
        a = 0x183718d8
        while a < 0x18371b40:
            op, ln, h = u32(a) >> 16, u32(a) & 0xffff, u32(a + 4)
            a += 8
            if op == 0xffff:
                continue
            regs, found, o, n = {}, [], h, 0
            while n < 400:
                done = False
                for i in md.disasm(d[o - BASE:o - BASE + 0x800], o):
                    n += 1
                    o = i.address + i.size
                    mm = re.match(r"#(-?(?:0x)?[0-9a-f]+),(r\d+)$", i.op_str)
                    if i.mnemonic in ("mov", "movi20") and mm:
                        regs[mm.group(2)] = int(mm.group(1), 0)
                    elif i.mnemonic == "mov" and re.match(r"r\d+,r\d+$", i.op_str):
                        s_, t_ = i.op_str.split(",")
                        if s_ in regs:
                            regs[t_] = regs[s_]
                        else:
                            regs.pop(t_, None)
                    else:
                        mm = re.match(r"(r\d+),@(?:\((\d+),(r\d+)\)|(r\d+))$", i.op_str)
                        if i.mnemonic == "mov.w" and mm and mm.group(1) in regs:
                            off = int(mm.group(2) or 0)
                            if off in (0, 2):
                                found.append((off, regs[mm.group(1)] & 0xffff))
                    if i.mnemonic == "rts" or n >= 400:
                        done = True
                        break
                if done:
                    break
                o += 2
            kl = sorted({v for off, v in found if off == 2 and 0x400 <= v < 0x500})
            ty = [v for off, v in found if off == 0 and v < 0x100]
            print("%04x %s %08x class %s type %s" % (
                op, "var " if ln == 0xffff else "%4d" % ln, h,
                " ".join("%04x" % k for k in kl) or "-", " ".join("%02x" % t for t in ty) or "-"))
    elif cmd == "dis":
        md = capstone.Cs(capstone.CS_ARCH_SH, capstone.CS_MODE_BIG_ENDIAN | capstone.CS_MODE_SH2A)
        a, e = int(sys.argv[3], 16), int(sys.argv[4], 16)
        o = a
        while o < e:
            for i in md.disasm(d[o - BASE:e - BASE], o):
                s = "%08x  %-8s %s" % (i.address, i.mnemonic, i.op_str)
                m = re.match(r"(0x[0-9a-f]+)$", i.op_str.split(",")[0])
                if i.mnemonic == "mov.l" and m and BASE <= int(m.group(1), 16) < BASE + len(d):
                    v = u32(int(m.group(1), 16))
                    t = cstr(v)
                    s += "   ; =%08x%s" % (v, ' "%s"' % t if t else "")
                print(s)
                o = i.address + i.size
            if o < e:
                print("%08x  .word %04x" % (o, struct.unpack(">H", d[o - BASE:o - BASE + 2])[0]))
                o += 2


if __name__ == "__main__":
    main()
