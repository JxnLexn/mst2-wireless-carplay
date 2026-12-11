#!/usr/bin/env python3
"""Prepare private Phase C files offline from exact user-supplied inputs.

This program makes no network connection and never writes to a vehicle.
The output includes patched proprietary executables and must stay private.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUN = Path(__file__).parent / "install/run.sh"
PROFILE = ROOT / "tools/profiles/p0254t-wa.json"
STOCK_SHA = "406c3e25fc0b13d3865609054ee8f14d29f932976039cda9872851c8b40cde94"
OLD = b"   command /tsd/bin/wirelessadapter/tsd.mibstd2.system.wirelessadapter.main -control=tsd.wirelessadapter.control\n"
NEW = b"   command /bin/sh /tsd/var/wcp-bt/run.sh -control=tsd.wirelessadapter.control\n"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def cpu_config(original: bytes) -> bytes:
    if sha256(original) != STOCK_SHA:
        raise ValueError("cpu.conf does not match the recorded P0254 starting state")
    if original.count(OLD) != 1 or b"\r" in original or b"\0" in original:
        raise ValueError("stock wireless adapter command is not unique and unchanged")
    before = original.splitlines(keepends=True)
    modified = original.replace(OLD, NEW, 1)
    after = modified.splitlines(keepends=True)
    changed = [index for index, (old, new) in enumerate(zip(before, after, strict=True))
               if old != new]
    if len(changed) != 1:
        raise ValueError("expected exactly one changed cpu.conf line")
    prefix = b"".join(before[:changed[0]])
    service = prefix.rsplit(b"\nservice ", 1)[-1].split(b"\n", 1)[0]
    if service != b"iMX6.WLAdapter":
        raise ValueError("command does not belong to iMX6.WLAdapter")
    return modified


def artifacts(build_output: Path, probe_mode: str, include_wmm: bool, include_adf: bool,
              include_adf2: bool = False, include_adfw: bool = False,
              include_adft: bool = False, include_adfc: bool = False,
              include_adfe: bool = False) -> dict[str, bytes]:
    expected_input = json.loads(PROFILE.read_text(encoding="utf-8"))["wa"]["sha256"]
    result = {}
    modes = (probe_mode, "restore") + (("wmm",) if include_wmm else ()) + \
            (("adf",) if include_adf else ()) + (("adf2",) if include_adf2 else ()) + \
            (("adfw",) if include_adfw else ()) + (("adft",) if include_adft else ()) + \
            (("adfc",) if include_adfc else ()) + (("adfe",) if include_adfe else ())
    for mode in modes:
        folder = build_output / mode
        record = json.loads((folder / "build.json").read_text(encoding="utf-8"))
        binary = (folder / "tsd.mibstd2.system.wirelessadapter.main").read_bytes()
        if record["mode"] != mode or record["input_sha256"] != expected_input or \
                sha256(binary) != record["output_sha256"]:
            raise ValueError(f"{mode} build artifact does not match its verified manifest")
        result["wa.probe" if mode == probe_mode else f"wa.{mode}"] = binary
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu-conf", type=Path, required=True)
    parser.add_argument("--build-output", type=Path, required=True)
    parser.add_argument("--probe-mode", choices=("probe", "probe-v2", "probe-v3", "probe-v4", "probe-v5", "probe-v6", "probe-v7a", "probe-v7b1", "probe-v7b1b", "probe-v7b1c", "probe-v7b2", "probe-v7b2a", "probe-v7c1"), default="probe")
    parser.add_argument("--include-wmm", action="store_true", help="include the Phase W AP probe")
    parser.add_argument("--include-adf", action="store_true", help="include the read-only Phase D probe")
    parser.add_argument("--include-adf2", action="store_true", help="include the read-only Phase E0 probe")
    parser.add_argument("--include-adfw", action="store_true", help="include the bounded Phase E1 write probe")
    parser.add_argument("--include-adft", action="store_true", help="include the read-only Phase O8 module-clock probe")
    parser.add_argument("--include-adfc", action="store_true", help="include the Phase E2 code write and readback probe")
    parser.add_argument("--include-adfe", action="store_true", help="include the Phase E3 one-boot entry probe")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.expanduser().resolve()
    if output == ROOT or ROOT in output.parents:
        parser.error("--output must be outside this repository")
    if output.exists():
        parser.error("--output already exists; choose a new private directory")
    try:
        original = args.cpu_conf.read_bytes()
        files = {"cpu.conf.wcp": cpu_config(original), "run.sh": RUN.read_bytes()}
        if not files["run.sh"].startswith(b"#!/bin/sh\n") or b"\r" in files["run.sh"]:
            raise ValueError("invalid run.sh template")
        files.update(artifacts(args.build_output, args.probe_mode, args.include_wmm,
                               args.include_adf, args.include_adf2, args.include_adfw,
                               args.include_adft, args.include_adfc, args.include_adfe))
        os.umask(0o077)
        output.mkdir(mode=0o700, parents=True)
        for name, data in files.items():
            target = output / name
            target.write_bytes(data)
            target.chmod(0o700 if name == "run.sh" or name.startswith("wa.") else 0o600)
        checksums = [f"{sha256(data)}  {name}" for name, data in files.items()]
        checksums.append(f"{STOCK_SHA}  cpu.conf.stock")
        (output / "SHA256SUMS").write_text("\n".join(checksums) + "\n", encoding="ascii")
        print("Prepared private Phase C files: one cpu.conf command line changed")
        print(f"cpu.conf.wcp SHA-256: {sha256(files['cpu.conf.wcp'])}")
        print("Artifacts: " + ", ".join(files) + ", SHA256SUMS")
    except (OSError, KeyError, ValueError, json.JSONDecodeError) as error:
        print(f"Preparation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
