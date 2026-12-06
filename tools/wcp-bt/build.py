#!/usr/bin/env python3
"""Build offline B2/C2 probe and restore copies from a user-supplied P0254 binary.

This program writes only into --output. It never connects to a head unit.
The output contains proprietary executable bytes and must stay private.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PROFILE_V1 = ROOT / "tools/profiles/p0254t-wa.json"
PROFILE_V2 = ROOT / "tools/profiles/p0254t-wa-c2v2.json"
PROFILE_V3 = ROOT / "tools/profiles/p0254t-wa-c2v3.json"
PROFILE_WMM = ROOT / "tools/profiles/p0254t-wa-wmm.json"
SOURCE_BT = Path(__file__).with_name("wcp_bt.c")
SOURCE_WMM = Path(__file__).with_name("wcp_wmm.c")
UPSTREAM_COMMIT = "80e9e0cb7dd387e2fb97b7f142c7b941430209ff"
MODES = {"probe": 1, "probe-v2": 1, "probe-v3": 1, "restore": 2, "wmm": 3}
HOOKS_V1 = {"WA_REGISTER_CALLBACKS": "waa_wa_entry", "WA_PARSE": "wcp_rx"}
HOOKS_V2 = {**HOOKS_V1, "WA_DISCONNECT_DEVICE": "wcp_disconnect"}
HOOKS_WMM = {"WA_MEMCPY": "wcp_ap_edca"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def upstream_modules(path: Path):
    actual = subprocess.check_output(
        ["git", "-C", str(path), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != UPSTREAM_COMMIT:
        raise ValueError(f"upstream checkout must be commit {UPSTREAM_COMMIT}")
    dirty = subprocess.check_output(
        ["git", "-C", str(path), "status", "--porcelain", "--untracked-files=no"], text=True
    ).strip()
    if dirty:
        raise ValueError("upstream tracked files must be unchanged")
    for relative in ("installer/elf.py", "installer/patching.py", "native/runtime/linker.py",
                     "native/runtime/hif.h"):
        if not (path / relative).is_file():
            raise ValueError(f"missing upstream file: {relative}")
    sys.path.insert(0, str(path))
    from installer.elf import Image, arm_bl_decode
    from installer.patching import patch_image
    from native.runtime.linker import link
    return Image, arm_bl_decode, patch_image, link


def binding(raw: bytes, profile: dict, selected_hooks: dict, Image, arm_bl_decode) -> dict:
    if sha256(raw) != profile["sha256"]:
        raise ValueError("input SHA-256 does not match the B1 profile")
    image = Image(raw, "ET_EXEC")
    constants = {name: int(value, 16) for name, value in profile["functions"].items()}
    for name, symbol in profile["imports"].items():
        constants[name] = image.function(symbol)
    for name, expected in profile.get("import_addresses", {}).items():
        if constants[name] != int(expected, 16):
            raise ValueError(f"import {name} has an unexpected P0254 address")
    constants.update({name: int(value, 16) for name, value in profile["layout"].items()})
    hooks = []
    for hook in profile["hooks"]:
        at = int(hook["at"], 16)
        actual = arm_bl_decode(image.word(at), at)
        if actual != constants[hook["target"]]:
            raise ValueError(f"hook {at:#x} has an unexpected stock target")
        if hook["target"] in selected_hooks:
            hooks.append({"at": at, "kind": "bl", "expected": actual,
                          "runtime": selected_hooks[hook["target"]]})
    if len(hooks) != len(selected_hooks):
        raise ValueError("profile does not contain all requested hook sites")
    image.note_header()
    return {"sha256": profile["sha256"], "base": image.base,
            "constants": constants, "hooks": hooks}


def write_header(binding_data: dict, path: Path) -> None:
    lines = ["#ifndef WAA_PROFILE_GENERATED_H", "#define WAA_PROFILE_GENERATED_H",
             "#define WAA_STRING_INNER(x) #x", "#define WAA_STRING(x) WAA_STRING_INNER(x)"]
    lines += [f"#define {name} 0x{value:x}" for name, value in sorted(binding_data["constants"].items())]
    path.write_text("\n".join(lines + ["#endif", ""]), encoding="ascii")


def build(mode: str, raw: bytes, upstream: Path, output: Path, clang: str,
          binding_data: dict, patch_image, link) -> dict:
    target_dir = output / mode
    target_dir.mkdir(mode=0o700)
    write_header(binding_data, target_dir / "profile_generated.h")
    source = SOURCE_WMM if mode == "wmm" else SOURCE_BT
    obj = target_dir / "wcp_bt.o"
    linked = target_dir / "wcp_bt.elf"
    flags = ["-target", "armv7-none-eabi", "-marm", "-mcpu=cortex-a9",
             "-ffreestanding", "-nostdlib", "-fno-pic", "-fno-unwind-tables",
             "-fno-asynchronous-unwind-tables", "-fno-addrsig", "-fno-vectorize",
             "-fno-slp-vectorize", "-fno-stack-protector", "-O2", "-ffunction-sections",
             "-Wall", "-Werror", f"-DWCP_MODE={MODES[mode]}",
             "-I", str(target_dir), "-I", str(upstream / "native/runtime")]
    if mode in ("probe-v2", "probe-v3"):
        flags.append("-DWCP_V2=1")
    if mode == "probe-v3":
        flags.append("-DWCP_V3=1")
    subprocess.run([clang, *flags, "-c", str(source), "-o", str(obj)], check=True)
    link(obj, binding_data["base"], linked, "wa")
    extension = linked.read_bytes()
    patched = patch_image(raw, extension, binding_data, "runtime")
    target = target_dir / "tsd.mibstd2.system.wirelessadapter.main"
    target.write_bytes(patched)
    record = {
        "mode": mode,
        "input_sha256": binding_data["sha256"],
        "output_sha256": sha256(patched),
        "extension_sha256": sha256(extension),
        "source_sha256": sha256(source.read_bytes()),
        "base": hex(binding_data["base"]),
        "hooks": [{"at": hex(hook["at"]), "stock": hex(hook["expected"]),
                   "runtime": hook["runtime"]} for hook in binding_data["hooks"]],
        "compiler": subprocess.check_output([clang, "--version"], text=True).splitlines()[0],
        "upstream_commit": UPSTREAM_COMMIT,
    }
    (target_dir / "build.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"{mode}: built privately, {len(binding_data['hooks'])} hooks, SHA-256 {record['output_sha256']}")
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("probe", "probe-v2", "probe-v3", "restore", "wmm", "both", "all"), default="both")
    parser.add_argument("--clang", default=shutil.which("clang", path="/opt/homebrew/opt/llvm/bin") or "clang")
    args = parser.parse_args()
    output = args.output.expanduser().resolve()
    if output == ROOT or ROOT in output.parents:
        parser.error("--output must be outside this repository")
    if output.exists():
        parser.error("--output already exists; choose a new private directory")
    try:
        Image, arm_bl_decode, patch_image, link = upstream_modules(args.upstream.resolve())
        raw = args.binary.read_bytes()
        os.umask(0o077)
        output.mkdir(mode=0o700, parents=True)
        modes = ("probe", "restore") if args.mode == "both" else \
                tuple(MODES) if args.mode == "all" else (args.mode,)
        for mode in modes:
            profile_path = PROFILE_WMM if mode == "wmm" else \
                           PROFILE_V3 if mode == "probe-v3" else \
                           PROFILE_V2 if mode == "probe-v2" else PROFILE_V1
            profile = json.loads(profile_path.read_text(encoding="utf-8"))["wa"]
            selected_hooks = HOOKS_WMM if mode == "wmm" else \
                             HOOKS_V2 if mode in ("probe-v2", "probe-v3") else HOOKS_V1
            binding_data = binding(raw, profile, selected_hooks, Image, arm_bl_decode)
            build(mode, raw, args.upstream.resolve(), output, args.clang,
                  binding_data, patch_image, link)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
