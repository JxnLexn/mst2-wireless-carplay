#!/usr/bin/env python3
"""Generate a symbol-name stub for linking against a QNX library.

The stub contains no QNX code. At runtime the loader uses the real library
with the same SONAME.

    python3 mkstub.py libc.so.3 out.S dlsym write getenv ...
"""
import sys


def main():
    soname, out, *names = sys.argv[1:]
    lines = ["\t.syntax unified", "\t.text"]
    for n in names:
        lines += [f"\t.globl {n}", f"\t.type {n}, %function", f"{n}:", "\tbx lr"]
    open(out, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
