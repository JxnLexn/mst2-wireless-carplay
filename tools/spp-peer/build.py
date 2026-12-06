#!/usr/bin/env python3
"""Build the Phase C2b macOS SPP peer app in a private directory."""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def build(output: Path) -> Path:
    output = output.expanduser().resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("output must be outside this repository")
    if output.exists():
        raise ValueError("output already exists; choose a fresh private directory")
    os.umask(0o077)
    executable = output / "SPPPeer.app/Contents/MacOS/spp_peer"
    executable.parent.mkdir(mode=0o700, parents=True)
    cache = output / "module-cache"
    cache.mkdir(mode=0o700)
    shutil.copyfile(HERE / "Info.plist", output / "SPPPeer.app/Contents/Info.plist")
    subprocess.run(["swiftc", "-O", "-swift-version", "5", "-framework",
                    "IOBluetooth", "-module-cache-path", str(cache),
                    "-Xcc", f"-fmodules-cache-path={cache}", "-o", str(executable),
                    str(HERE / "spp_peer.swift")], check=True)
    subprocess.run(["codesign", "-s", "-", "-f", str(output / "SPPPeer.app")], check=True)
    subprocess.run(["codesign", "--verify", str(output / "SPPPeer.app")], check=True)
    print(f"Private app: {output / 'SPPPeer.app'}")
    print(f"Executable SHA-256: {hashlib.sha256(executable.read_bytes()).hexdigest()}")
    return executable


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        build(args.output)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
