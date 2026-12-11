#!/usr/bin/env python3
"""Prepare private Phase S installation files offline from user-supplied inputs.

This produces the two P0254T cpu.conf variants and copies the locally built
library and the one-boot SAL selector. It does not connect to a head unit.
"""
import argparse
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STOCK_SHA = "406c3e25fc0b13d3865609054ee8f14d29f932976039cda9872851c8b40cde94"
WA_OLD = b"   command /tsd/bin/wirelessadapter/tsd.mibstd2.system.wirelessadapter.main -control=tsd.wirelessadapter.control\n"
WA_NEW = b"   command /bin/sh /tsd/var/wcp-bt/run.sh -control=tsd.wirelessadapter.control\n"
SAL_OLD = b"   command /tsd/bin/sal/tsd.mibstd2.sal.main\n"
SAL_NEW = b"   command /bin/sh /tsd/var/wcp-pair/run.sh\n"


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def replace_one(data, old, new, service):
    if data.count(old) != 1:
        raise ValueError(f"Expected exactly one {service} command line")
    result = data.replace(old, new, 1)
    before, after = data.splitlines(keepends=True), result.splitlines(keepends=True)
    changed = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
    if len(before) != len(after) or len(changed) != 1:
        raise ValueError(f"More than one {service} line changed")
    block = result[:sum(len(x) for x in after[:changed[0]])].rsplit(b"\nservice ", 1)[1].split(b"\n", 1)[0]
    if block != service.encode():
        raise ValueError(f"Command line is outside the {service} service")
    return result


def build(stock_path, lib_path):
    data = stock_path.read_bytes()
    if sha(data) != STOCK_SHA:
        raise ValueError("The cpu.conf input is not the expected P0254T baseline")
    if b"\r" in data or b"\0" in data:
        raise ValueError("Unexpected line endings or NUL in cpu.conf")
    phase_c = replace_one(data, WA_OLD, WA_NEW, "iMX6.WLAdapter")
    files = {
        "cpu.conf.s": replace_one(data, SAL_OLD, SAL_NEW, "iMX6.SAL"),
        "cpu.conf.cs": replace_one(phase_c, SAL_OLD, SAL_NEW, "iMX6.SAL"),
        "run.sh": (HERE / "install/run.sh").read_bytes(),
        "wcp_s.so": lib_path.read_bytes(),
    }
    if not files["run.sh"].startswith(b"#!/bin/sh\n") or b"\r" in files["run.sh"]:
        raise ValueError("Invalid run.sh")
    if files["wcp_s.so"][:4] != b"\x7fELF":
        raise ValueError("The library input is not an ELF file")
    return data, phase_c, files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu-conf", type=Path, required=True, help="your locally saved original P0254T cpu.conf")
    parser.add_argument("--library", type=Path, required=True, help="your locally built wcp_s.so")
    parser.add_argument("--output", type=Path, required=True, help="new private output directory outside this repository")
    args = parser.parse_args()
    output = args.output.resolve()
    if output == ROOT or ROOT in output.parents:
        parser.error("--output must be outside this public repository")
    stock, phase_c, files = build(args.cpu_conf, args.library)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    lines = []
    for name, blob in files.items():
        path = output / name
        path.write_bytes(blob)
        path.chmod(0o600)
        lines.append(f"{sha(blob)}  {name}")
    lines.append(f"{sha(stock)}  original cpu.conf input")
    lines.append(f"{sha(phase_c)}  Phase C cpu.conf variant")
    (output / "SHA256SUMS").write_text("\n".join(lines) + "\n")
    print(f"Prepared {len(files)} files in {output}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
