"""Small big-endian SH-2A assembler and emulator for the IE pre-handler.

The assembler checks instruction ranges and resolves branch labels. The
separate emulator decodes the resulting bytes and models delay slots. The
host test compares emitted instructions with Capstone and exercises the code
against simulated memory. These checks do not prove execution on the module.
"""
import struct


def _reg(r):
    assert isinstance(r, str) and r.startswith("r") and 0 <= int(r[1:]) <= 15, r
    return int(r[1:])


class Asm:
    def __init__(self, base):
        assert base % 4 == 0
        self.base = base
        self.items = []  # (kind, size, encoder, text)
        self.labels = {}

    # ---- Assembly layout ----
    def _here(self):
        return self.base + sum(i[1] for i in self.items)

    def label(self, name):
        assert name not in self.labels, name
        self.labels[name] = self._here()

    def _ins(self, enc, text):
        assert self._here() % 2 == 0
        self.items.append(("ins", 2, enc, text))

    def align4(self):
        if self._here() % 4:
            self.items.append(("data", 2, lambda pc: b"\0\0", None))

    def long(self, value):
        assert self._here() % 4 == 0, "unaligned long"
        self.items.append(("data", 4, lambda pc: struct.pack(">I", value), None))

    def word(self, value):
        assert self._here() % 2 == 0
        self.items.append(("data", 2, lambda pc: struct.pack(">H", value), None))

    def bytes(self, data):
        data = bytes(data)
        self.items.append(("data", len(data), lambda pc: data, None))

    # ---- Instructions (SH-2A encodings, Capstone-style text) ----
    def _rr(self, hi, lo, rm, rn, text):
        m, n = _reg(rm), _reg(rn)
        self._ins(lambda pc: hi << 12 | n << 8 | m << 4 | lo, text)

    def mov(self, rm, rn): self._rr(0x6, 0x3, rm, rn, f"mov {rm},{rn}")
    def movb_ld(self, rm, rn): self._rr(0x6, 0x0, rm, rn, f"mov.b @{rm},{rn}")
    def movl_ld(self, rm, rn): self._rr(0x6, 0x2, rm, rn, f"mov.l @{rm},{rn}")
    def movb_st(self, rm, rn): self._rr(0x2, 0x0, rm, rn, f"mov.b {rm},@{rn}")
    def movl_st(self, rm, rn): self._rr(0x2, 0x2, rm, rn, f"mov.l {rm},@{rn}")
    def movl_push(self, rm, rn): self._rr(0x2, 0x6, rm, rn, f"mov.l {rm},@-{rn}")
    def movb_inc(self, rm, rn): self._rr(0x6, 0x4, rm, rn, f"mov.b @{rm}+,{rn}")
    def movl_inc(self, rm, rn): self._rr(0x6, 0x6, rm, rn, f"mov.l @{rm}+,{rn}")
    def add(self, rm, rn): self._rr(0x3, 0xC, rm, rn, f"add {rm},{rn}")
    def cmpeq(self, rm, rn): self._rr(0x3, 0x0, rm, rn, f"cmp/eq {rm},{rn}")
    def cmphs(self, rm, rn): self._rr(0x3, 0x2, rm, rn, f"cmp/hs {rm},{rn}")
    def tst(self, rm, rn): self._rr(0x2, 0x8, rm, rn, f"tst {rm},{rn}")
    def or_(self, rm, rn): self._rr(0x2, 0xB, rm, rn, f"or {rm},{rn}")
    def extub(self, rm, rn): self._rr(0x6, 0xC, rm, rn, f"extu.b {rm},{rn}")
    def extuw(self, rm, rn): self._rr(0x6, 0xD, rm, rn, f"extu.w {rm},{rn}")

    def _imm8(self, hi, n, imm, text):
        assert -128 <= imm <= 127, imm
        self._ins(lambda pc: hi << 12 | n << 8 | (imm & 0xFF), text)

    def movi(self, imm, rn): self._imm8(0xE, _reg(rn), imm, f"mov #{imm},{rn}")
    def addi(self, imm, rn): self._imm8(0x7, _reg(rn), imm, f"add #{imm},{rn}")

    def cmpeq_r0(self, imm):
        assert -128 <= imm <= 127
        self._ins(lambda pc: 0x8800 | (imm & 0xFF), f"cmp/eq #{imm},r0")

    def _n(self, code, rn, text):
        n = _reg(rn)
        self._ins(lambda pc: 0x4000 | n << 8 | code, text)

    def shll8(self, rn): self._n(0x18, rn, f"shll8 {rn}")
    def shlr8(self, rn): self._n(0x19, rn, f"shlr8 {rn}")
    def dt(self, rn): self._n(0x10, rn, f"dt {rn}")
    def jsr(self, rm): self._n(0x0B, rm, f"jsr @{rm}")
    def jmp(self, rm): self._n(0x2B, rm, f"jmp @{rm}")
    def stsl_pr(self, rn): self._n(0x22, rn, f"sts.l pr,@-{rn}")
    def ldsl_pr(self, rm): self._n(0x26, rm, f"lds.l @{rm}+,pr")

    def nop(self): self._ins(lambda pc: 0x0009, "nop")

    def _disp(self, hi, disp, scale, limit, rx, text, form):
        assert disp % scale == 0 and 0 <= disp // scale <= limit, (form, disp)
        self._ins(lambda pc: hi | rx << 4 | disp // scale, text)

    def movb_ld_disp(self, disp, rm):
        self._disp(0x8400, disp, 1, 15, _reg(rm), f"mov.b @({disp},{rm}),r0", "mov.b @(d,Rm)")

    def movw_ld_disp(self, disp, rm):
        self._disp(0x8500, disp, 2, 15, _reg(rm), f"mov.w @({disp},{rm}),r0", "mov.w @(d,Rm)")

    def movb_st_disp(self, disp, rn):
        self._disp(0x8000, disp, 1, 15, _reg(rn), f"mov.b r0,@({disp},{rn})", "mov.b R0,@(d,Rn)")

    def movw_st_disp(self, disp, rn):
        self._disp(0x8100, disp, 2, 15, _reg(rn), f"mov.w r0,@({disp},{rn})", "mov.w R0,@(d,Rn)")

    def movl_ld_disp(self, disp, rm, rn):
        n, m = _reg(rn), _reg(rm)
        assert disp % 4 == 0 and 0 <= disp // 4 <= 15
        self._ins(lambda pc: 0x5000 | n << 8 | m << 4 | disp // 4, f"mov.l @({disp},{rm}),{rn}")

    def movl_st_disp(self, rm, disp, rn):
        n, m = _reg(rn), _reg(rm)
        assert disp % 4 == 0 and 0 <= disp // 4 <= 15
        self._ins(lambda pc: 0x1000 | n << 8 | m << 4 | disp // 4, f"mov.l {rm},@({disp},{rn})")

    # PC-relative target by label; render absolute address like Capstone
    def _pcrel(self, hi, n, label, scale, mnem):
        def enc(pc):
            t = self.labels[label]
            basis = (pc & ~3) + 4 if scale == 4 else pc + 4
            assert t % scale == 0 and t >= basis and (t - basis) // scale <= 255, (mnem, label)
            return hi | n << 8 | (t - basis) // scale
        reg = "r0" if mnem == "mova" else f"r{n}"
        self._ins(enc, lambda: f"{mnem} 0x{self.labels[label]:x},{reg}")

    def movw_pc(self, label, rn): self._pcrel(0x9000, _reg(rn), label, 2, "mov.w")
    def movl_pc(self, label, rn): self._pcrel(0xD000, _reg(rn), label, 4, "mov.l")
    def mova(self, label): self._pcrel(0xC700, 0, label, 4, "mova")

    def _branch8(self, hi, label, mnem):
        def enc(pc):
            d = self.labels[label] - (pc + 4)
            assert d % 2 == 0 and -256 <= d <= 254, (mnem, label, d)
            return hi | (d // 2) & 0xFF
        self._ins(enc, lambda: f"{mnem} 0x{self.labels[label]:x}")

    def bt(self, label): self._branch8(0x8900, label, "bt")
    def bf(self, label): self._branch8(0x8B00, label, "bf")

    def bra(self, label):
        def enc(pc):
            d = self.labels[label] - (pc + 4)
            assert d % 2 == 0 and -4096 <= d <= 4094, ("bra", label, d)
            return 0xA000 | (d // 2) & 0xFFF
        self._ins(enc, lambda: f"bra 0x{self.labels[label]:x}")

    # ---- Result ----
    def assemble(self):
        out, listing, pc = bytearray(), [], self.base
        for kind, size, enc, text in self.items:
            if kind == "ins":
                out += struct.pack(">H", enc(pc))
                listing.append((pc, text() if callable(text) else text))
            else:
                b = enc(pc)
                assert len(b) == size
                out += b
            pc += size
        return bytes(out), listing


# ----------------------------------------------------------------------------------------------
# Emulator


class EmuStop(Exception):
    pass


class Mem:
    """Byte-addressed big-endian memory; 0x3c... aliases uncached 0x1c...."""

    def __init__(self):
        self.b = {}
        self.writes = []  # (canonical address, size)

    @staticmethod
    def canon(a):
        a &= 0xFFFFFFFF
        return a - 0x20000000 if 0x3c000000 <= a < 0x40000000 else a

    def load(self, a, data):
        for i, x in enumerate(data):
            self.b[self.canon(a + i)] = x

    def rd(self, a, n):
        out = 0
        for i in range(n):
            c = self.canon(a + i)
            if c not in self.b:
                raise EmuStop(f"read from unmapped memory 0x{a + i:08x}")
            out = out << 8 | self.b[c]
        return out

    def wr(self, a, n, v):
        if n > 1 and a % n:
            raise EmuStop(f"unaligned access 0x{a:08x}/{n}")
        self.writes.append((self.canon(a), n))
        for i in range(n):
            c = self.canon(a + i)
            if c not in self.b:
                raise EmuStop(f"write to unmapped memory 0x{a + i:08x}")
            self.b[c] = v >> (8 * (n - 1 - i)) & 0xFF

    def bytes(self, a, n):
        return bytes(self.b[self.canon(a + i)] for i in range(n))


def _sx8(v):
    v &= 0xFF
    return v - 0x100 if v & 0x80 else v


def _sx16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


class Cpu:
    def __init__(self, mem):
        self.m = mem
        self.r = [0] * 16
        self.pc = 0
        self.pr = 0
        self.t = 0
        self.stubs = {}  # address -> function(cpu); return through PR
        self.steps = 0

    def _set(self, n, v):
        self.r[n] = v & 0xFFFFFFFF

    def run(self, limit=200000):
        while True:
            if self.pc in self.stubs:
                if self.stubs[self.pc](self) == "stop":
                    return
                self.pc = self.pr
                continue
            self.steps += 1
            if self.steps > limit:
                raise EmuStop("step limit exceeded (possible loop)")
            target = self._exec(self.pc, delay=False)
            if target is None:
                self.pc += 2
            elif target[0] == "delayed":
                slot = self.pc + 2
                if self._exec(slot, delay=True) is not None:
                    raise EmuStop(f"branch in delay slot 0x{slot:08x}")
                self.pc = target[1]
            else:
                self.pc = target[1]

    def _exec(self, pc, delay):
        op = self.m.rd(pc, 2)
        r, m = self.r, self.m
        n, mm, lo, d8 = op >> 8 & 15, op >> 4 & 15, op & 15, op & 0xFF
        hi = op >> 12
        if op == 0x0009:
            return None
        if hi == 0x6:
            if lo == 0x3:
                self._set(n, r[mm])
            elif lo == 0x0:
                self._set(n, _sx8(m.rd(r[mm], 1)))
            elif lo == 0x2:
                self._set(n, m.rd(r[mm], 4))
            elif lo == 0x4:
                v = _sx8(m.rd(r[mm], 1))
                if n != mm:
                    self._set(mm, r[mm] + 1)
                self._set(n, v)
            elif lo == 0x6:
                v = m.rd(r[mm], 4)
                if n != mm:
                    self._set(mm, r[mm] + 4)
                self._set(n, v)
            elif lo == 0xC:
                self._set(n, r[mm] & 0xFF)
            elif lo == 0xD:
                self._set(n, r[mm] & 0xFFFF)
            else:
                raise EmuStop(f"unknown instruction {op:04x} at 0x{pc:08x}")
            return None
        if hi == 0x2:
            if lo == 0x0:
                m.wr(r[n], 1, r[mm])
            elif lo == 0x2:
                m.wr(r[n], 4, r[mm])
            elif lo == 0x6:
                v = r[mm]
                self._set(n, r[n] - 4)
                m.wr(r[n], 4, v)
            elif lo == 0x8:
                self.t = int(r[n] & r[mm] == 0)
            elif lo == 0xB:
                self._set(n, r[n] | r[mm])
            else:
                raise EmuStop(f"unknown instruction {op:04x} at 0x{pc:08x}")
            return None
        if hi == 0x3:
            if lo == 0xC:
                self._set(n, r[n] + r[mm])
            elif lo == 0x0:
                self.t = int(r[n] == r[mm])
            elif lo == 0x2:
                self.t = int(r[n] >= r[mm])
            else:
                raise EmuStop(f"unknown instruction {op:04x} at 0x{pc:08x}")
            return None
        if hi == 0xE:
            self._set(n, _sx8(d8))
            return None
        if hi == 0x7:
            self._set(n, r[n] + _sx8(d8))
            return None
        if hi == 0x5:
            self._set(n, m.rd(r[mm] + 4 * lo, 4))
            return None
        if hi == 0x1:
            m.wr(r[n] + 4 * lo, 4, r[mm])
            return None
        if hi == 0x9:
            if delay:
                raise EmuStop("PC-relative access in delay slot")
            self._set(n, _sx16(m.rd(pc + 4 + 2 * d8, 2)))
            return None
        if hi == 0xD:
            if delay:
                raise EmuStop("PC-relative access in delay slot")
            self._set(n, m.rd((pc & ~3) + 4 + 4 * d8, 4))
            return None
        if op >> 8 == 0xC7:
            if delay:
                raise EmuStop("mova in delay slot")
            self._set(0, (pc & ~3) + 4 + 4 * d8)
            return None
        if hi == 0x8:
            sub = op >> 8 & 15
            dd = op & 15
            if sub == 0x4:
                self._set(0, _sx8(m.rd(r[mm] + dd, 1)))
            elif sub == 0x5:
                self._set(0, _sx16(m.rd(r[mm] + 2 * dd, 2)))
            elif sub == 0x0:
                m.wr(r[mm] + dd, 1, r[0])
            elif sub == 0x1:
                m.wr(r[mm] + 2 * dd, 2, r[0])
            elif sub == 0x8:
                self.t = int(r[0] == _sx8(d8) & 0xFFFFFFFF)
            elif sub in (0x9, 0xB):
                if delay:
                    raise EmuStop("bedingter branch in delay slot")
                if self.t == (1 if sub == 0x9 else 0):
                    return ("now", pc + 4 + 2 * _sx8(d8))
            else:
                raise EmuStop(f"unknown instruction {op:04x} at 0x{pc:08x}")
            return None
        if hi == 0xA:
            d = op & 0xFFF
            d = d - 0x1000 if d & 0x800 else d
            return ("delayed", pc + 4 + 2 * d)
        if hi == 0x4:
            if d8 == 0x18:
                self._set(n, r[n] << 8)
            elif d8 == 0x19:
                self._set(n, r[n] >> 8)
            elif d8 == 0x10:
                self._set(n, r[n] - 1)
                self.t = int(r[n] == 0)
            elif d8 == 0x0B:
                tgt = r[n]
                self.pr = pc + 4
                return ("delayed", tgt)
            elif d8 == 0x2B:
                return ("delayed", r[n])
            elif d8 == 0x22:
                self._set(n, r[n] - 4)
                m.wr(r[n], 4, self.pr)
            elif d8 == 0x26:
                self.pr = m.rd(r[n], 4)
                self._set(n, r[n] + 4)
            else:
                raise EmuStop(f"unknown instruction {op:04x} at 0x{pc:08x}")
            return None
        raise EmuStop(f"unknown instruction {op:04x} at 0x{pc:08x}")
