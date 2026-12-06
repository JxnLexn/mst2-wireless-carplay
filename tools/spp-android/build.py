#!/usr/bin/env python3
"""Build the C2b Android 19 SPP peer into a private output directory."""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
import zipfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def run(*args: object) -> None:
    subprocess.run([str(arg) for arg in args], check=True)


def build(output: Path, sdk: Path) -> Path:
    output = output.expanduser().resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("output must be outside this repository")
    if output.exists():
        raise ValueError("output already exists; choose a fresh private directory")

    tools = sdk / "build-tools/34.0.0"
    android_jar = sdk / "platforms/android-19/android.jar"
    for path in (android_jar, tools / "aapt2", tools / "d8",
                 tools / "zipalign", tools / "apksigner"):
        if not path.is_file():
            raise FileNotFoundError(f"missing Android SDK component: {path}")

    os.umask(0o077)
    output.mkdir(parents=True, mode=0o700)
    classes = output / "classes"
    dex = output / "dex"
    classes.mkdir(mode=0o700)
    dex.mkdir(mode=0o700)
    base = output / "base.apk"
    unsigned = output / "unsigned.apk"
    aligned = output / "aligned.apk"
    target = output / "wcp-spptest.apk"
    java = HERE / "src/de/wcp/spptest/Main.java"

    run(tools / "aapt2", "link", "-I", android_jar, "--manifest",
        HERE / "AndroidManifest.xml", "-o", base)
    run("javac", "-Xlint:-options", "-source", "8", "-target", "8",
        "-bootclasspath", android_jar, "-classpath", android_jar,
        "-d", classes, java)
    class_files = sorted(classes.rglob("*.class"))
    if not class_files:
        raise ValueError("javac produced no class files")
    run(tools / "d8", "--min-api", "19", "--lib", android_jar,
        "--output", dex, *class_files)
    unsigned.write_bytes(base.read_bytes())
    with zipfile.ZipFile(unsigned, "a") as apk:
        apk.write(dex / "classes.dex", "classes.dex")
    run(tools / "zipalign", "-f", "4", unsigned, aligned)

    # This freshly generated local test key is never copied into the repository.
    keystore = output / "debug.keystore"
    run("keytool", "-genkeypair", "-keystore", keystore,
        "-storepass", "android", "-keypass", "android", "-alias", "wcp-test",
        "-dname", "CN=WCP SPP Test", "-keyalg", "RSA", "-keysize", "2048",
        "-validity", "3650")
    run(tools / "apksigner", "sign", "--ks", keystore,
        "--ks-pass", "pass:android", "--key-pass", "pass:android",
        "--min-sdk-version", "19", "--out", target, aligned)
    run(tools / "apksigner", "verify", "--min-sdk-version", "19", target)
    print(f"Private APK: {target}")
    print(f"SHA-256: {hashlib.sha256(target.read_bytes()).hexdigest()}")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sdk", type=Path, default=Path(os.environ.get(
        "ANDROID_SDK_ROOT", "/opt/homebrew/share/android-commandlinetools")))
    args = parser.parse_args()
    try:
        build(args.output, args.sdk)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
