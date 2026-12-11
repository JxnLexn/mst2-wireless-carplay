#!/usr/bin/env python3
"""Set ARM ELF e_flags to the value observed in the unit's QNX libraries.

lld writes 0x5000200. The historical comparison found 0x5000002 in the
factory libraries and QNX 6.5 libc, and the loader rejects zero flags.
"""
import struct
import sys

path = sys.argv[1]
d = bytearray(open(path, "rb").read())
assert d[:4] == b"\x7fELF" and d[4] == 1 and d[5] == 1 and struct.unpack_from("<H", d, 18)[0] == 40
old = struct.unpack_from("<I", d, 36)[0]
assert old >> 24 == 5, hex(old)
struct.pack_into("<I", d, 36, 0x5000002)
open(path, "wb").write(d)
