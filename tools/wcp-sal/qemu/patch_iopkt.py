#!/usr/bin/env python3
"""Patch only a private QEMU fixture copy of io-pkt-v4.

The guest's startup-virt lacks cache metadata; replacing cache_init with a
return-zero stub permits loopback tests. Supply your own licensed binary.
"""
import struct, sys
p = sys.argv[1]
d = bytearray(open(p, "rb").read())
phoff, = struct.unpack_from("<I", d, 28)
phnum, = struct.unpack_from("<H", d, 44)
shoff, = struct.unpack_from("<I", d, 32)
shnum, shstr = struct.unpack_from("<HH", d, 48)
# Find cache_init in .dynsym.
secs = [struct.unpack_from("<10I", d, shoff + i * 40) for i in range(shnum)]
dynsym = next(s for s in secs if s[1] == 11)
dynstr = secs[dynsym[6]]
va = None
for i in range(dynsym[5] // 16):
    nm, val, sz, info, oth, shn = struct.unpack_from("<IIIBBH", d, dynsym[4] + 16 * i)
    end = d.index(b"\0", dynstr[4] + nm)
    if d[dynstr[4] + nm:end] == b"cache_init":
        va = val
assert va, "cache_init not found"
for i in range(phnum):
    t, off, v, pa, fs, ms, fl, al = struct.unpack_from("<8I", d, phoff + 32 * i)
    if t == 1 and v <= va < v + fs:
        o = off + va - v
        struct.pack_into("<II", d, o, 0xe3a00000, 0xe12fff1e)   # mov r0,#0; bx lr
        open(p, "wb").write(d)
        print(f"cache_init {va:#x} -> return 0")
        break
else:
    sys.exit("Segment not found")
