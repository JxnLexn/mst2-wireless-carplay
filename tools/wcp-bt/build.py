#!/usr/bin/env python3
"""Build offline B2/C2/W/D/E copies from user-supplied P0254 inputs.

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
PROFILE_V4 = ROOT / "tools/profiles/p0254t-wa-v4.json"
PROFILE_V7A = ROOT / "tools/profiles/p0254t-wa-v7a.json"
PROFILE_V7B1 = ROOT / "tools/profiles/p0254t-wa-v7b1.json"
PROFILE_V7B1B = ROOT / "tools/profiles/p0254t-wa-v7b1b.json"
PROFILE_V7B1C = ROOT / "tools/profiles/p0254t-wa-v7b1c.json"
PROFILE_V7B2 = ROOT / "tools/profiles/p0254t-wa-v7b2.json"
PROFILE_V7B2A = ROOT / "tools/profiles/p0254t-wa-v7b2a.json"
PROFILE_V7C1 = ROOT / "tools/profiles/p0254t-wa-v7c1.json"
PROFILE_WMM = ROOT / "tools/profiles/p0254t-wa-wmm.json"
PROFILE_ADF = ROOT / "tools/profiles/p0254t-wa-adf0.json"
PROFILE_ADFE = ROOT / "tools/profiles/p0254t-wa-adfe.json"
SOURCE_BT = Path(__file__).with_name("wcp_bt.c")
SOURCE_V7A = Path(__file__).with_name("wcp_bt_v7a.c")
SOURCE_V7B1 = Path(__file__).with_name("wcp_bt_v7b1.c")
SOURCE_V7B1B = Path(__file__).with_name("wcp_bt_v7b1b.c")
SOURCE_V7B1C = Path(__file__).with_name("wcp_bt_v7b1c.c")
SOURCE_V7C1 = Path(__file__).with_name("wcp_bt_v7c1.c")
SOURCE_V7B2A = Path(__file__).with_name("wcp_bt_v7b2a.c")
SOURCE_V7B2 = Path(__file__).with_name("wcp_bt_v7b2.c")
SOURCE_WMM = Path(__file__).with_name("wcp_wmm.c")
SOURCE_ADF = Path(__file__).with_name("wcp_adf.c")
SOURCE_ADF2 = Path(__file__).with_name("wcp_adf2.c")
SOURCE_ADFW = Path(__file__).with_name("wcp_adfw.c")
SOURCE_ADFT = Path(__file__).with_name("wcp_adft.c")
SOURCE_ADFC = Path(__file__).with_name("wcp_adfc.c")
SOURCE_ADFE = Path(__file__).with_name("wcp_adfe.c")
UPSTREAM_COMMIT = "80e9e0cb7dd387e2fb97b7f142c7b941430209ff"
MODES = {"probe": 1, "probe-v2": 1, "probe-v3": 1, "probe-v4": 1, "probe-v5": 1, "probe-v6": 1, "probe-v7a": 1, "probe-v7b1": 1, "probe-v7b1b": 1, "probe-v7b1c": 1, "probe-v7b2": 1, "probe-v7b2a": 1, "probe-v7c1": 1, "restore": 2, "wmm": 3, "adf": 4, "adf2": 5, "adfw": 6, "adft": 7, "adfc": 8, "adfe": 9}
HOOKS_V1 = {"WA_REGISTER_CALLBACKS": "waa_wa_entry", "WA_PARSE": "wcp_rx"}
HOOKS_V2 = {**HOOKS_V1, "WA_DISCONNECT_DEVICE": "wcp_disconnect"}
HOOKS_V4 = {**HOOKS_V2, "WA_CONNECT_DEVICE": "wcp_connect"}
HOOKS_WMM = {"WA_MEMCPY": "wcp_ap_edca"}
HOOKS_ADFE = {**HOOKS_V1, "WA_MEMCPY": "wcp_ap_hook"}
MODULE_SHA = "4a9c8bbdc61763fc3080368ed093ace13378f85da63f4f3ddb08c93d8a009933"
MODULE_BASE = 0x18010000
ADF_WINDOWS = (("ADF_EXP_1", 0x18010118, 16), ("ADF_EXP_2", 0x183718D8, 64),
               ("ADF_EXP_3", 0x1838F1B8, 64), ("ADF_EXP_4", 0x18391A9C, 32),
               ("ADF_EXP_5", 0x183A33E4, 64))
ADF2_WINDOWS = (("ADF2_EXP_DISP", 0x1838F1B8, 64),
                ("ADF2_EXP_TAB", 0x183A342C, 124),
                ("ADF2_EXP_HIP", 0x1839C418, 64))
ADFW_WINDOWS = (("ADFW_EXP_DISP", 0x1838F1B8, 64),
                ("ADFW_EXP_TAB", 0x183A342C, 124))
ADFT_WINDOWS = (("ADFT_EXP_DISP", 0x1838F1B8, 64),)
ADFC_WINDOWS = (("ADFC_EXP_DISP", 0x1838F1B8, 64),
                ("ADFC_EXP_TAB", 0x183A342C, 124))
ADFE_WINDOWS = (("ADFE_EXP_DISP", 0x1838F1B8, 64),
                ("ADFE_EXP_TAB", 0x183A342C, 124))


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


def write_adf_expected(module_image: bytes, path: Path, windows=ADF_WINDOWS,
                       guard="WCP_ADF_EXPECTED_H") -> str:
    if len(module_image) != 3751536 or sha256(module_image) != MODULE_SHA:
        raise ValueError("module image does not match the recorded UGZZF X101A_D408 image")
    lines = [f"#ifndef {guard}", f"#define {guard}", "#include <stdint.h>"]
    for name, address, length in windows:
        data = module_image[address - MODULE_BASE:address - MODULE_BASE + length]
        if len(data) != length:
            raise ValueError(f"missing module-image window {name}")
        lines.append(f"static const uint8_t {name}[{length}] = {{" +
                     ", ".join(f"0x{value:02x}" for value in data) + "};")
    path.write_text("\n".join(lines + ["#endif", ""]), encoding="ascii")
    return sha256(path.read_bytes())


def build(mode: str, raw: bytes, upstream: Path, output: Path, clang: str,
          binding_data: dict, patch_image, link, module_image: bytes | None = None,
          ie_config: Path | None = None) -> dict:
    target_dir = output / mode
    target_dir.mkdir(mode=0o700)
    write_header(binding_data, target_dir / "profile_generated.h")
    source = SOURCE_V7B2A if mode == "probe-v7b2a" else SOURCE_V7C1 if mode == "probe-v7c1" else SOURCE_V7B2 if mode == "probe-v7b2" else SOURCE_V7B1C if mode == "probe-v7b1c" else SOURCE_V7B1B if mode == "probe-v7b1b" else SOURCE_V7B1 if mode == "probe-v7b1" else SOURCE_V7A if mode == "probe-v7a" else SOURCE_ADFE if mode == "adfe" else SOURCE_ADFC if mode == "adfc" else SOURCE_ADFT if mode == "adft" else SOURCE_ADFW if mode == "adfw" else \
             SOURCE_ADF2 if mode == "adf2" else SOURCE_ADF if mode == "adf" else \
             SOURCE_WMM if mode == "wmm" else SOURCE_BT
    expected_hash = write_adf_expected(module_image, target_dir / "adf_expected.h") if mode == "adf" else \
                    write_adf_expected(module_image, target_dir / "adf2_expected.h", ADF2_WINDOWS,
                                       "WCP_ADF2_EXPECTED_H") if mode == "adf2" else \
                    write_adf_expected(module_image, target_dir / "adfw_expected.h", ADFW_WINDOWS,
                                       "WCP_ADFW_EXPECTED_H") if mode == "adfw" else \
                    write_adf_expected(module_image, target_dir / "adft_expected.h", ADFT_WINDOWS,
                                       "WCP_ADFT_EXPECTED_H") if mode == "adft" else \
                    write_adf_expected(module_image, target_dir / "adfc_expected.h", ADFC_WINDOWS,
                                       "WCP_ADFC_EXPECTED_H") if mode == "adfc" else \
                    write_adf_expected(module_image, target_dir / "adfe_expected.h", ADFE_WINDOWS,
                                       "WCP_ADFE_EXPECTED_H") if mode == "adfe" else None
    code_hash = None
    if mode in ("adfc", "adfe"):
        import ieh
        code, _, layout = ieh.build(ieh.load_ie(ie_config))
        if len(code) != 672 or len(code) % 4:
            raise ValueError("E2 pre-handler must be 672 bytes and word aligned")
        code_hash = sha256(code)
        header_path = target_dir / ("adfe_expected.h" if mode == "adfe" else "adfc_expected.h")
        header = header_path.read_text(encoding="ascii")
        prefix = "ADFE" if mode == "adfe" else "ADFC"
        code_declaration = f"#define {prefix}_CODE_LEN {len(code)}u\n" + \
                           f"static const uint8_t {prefix}_CODE[{len(code)}] = {{" + \
                           ", ".join(f"0x{value:02x}" for value in code) + "};\n"
        if mode == "adfe":
            code_declaration += f"#define ADFE_CNT_OFF 0x{layout['cnt'] - ieh.BASE:x}u\n" + \
                                f"#define ADFE_CNT_N {len(ieh.COUNTERS)}u\n"
        header_path.write_text(header.replace("#endif\n", code_declaration + "#endif\n"), encoding="ascii")
        expected_hash = sha256(header_path.read_bytes())
    obj = target_dir / "wcp_bt.o"
    linked = target_dir / "wcp_bt.elf"
    flags = ["-target", "armv7-none-eabi", "-marm", "-mcpu=cortex-a9",
             "-ffreestanding", "-nostdlib", "-fno-pic", "-fno-unwind-tables",
             "-fno-asynchronous-unwind-tables", "-fno-addrsig", "-fno-vectorize",
             "-fno-slp-vectorize", "-fno-stack-protector", "-O2", "-ffunction-sections",
             "-Wall", "-Werror", f"-DWCP_MODE={MODES[mode]}",
             "-I", str(target_dir), "-I", str(upstream / "native/runtime")]
    if mode in ("probe-v2", "probe-v3", "probe-v4", "probe-v5", "probe-v6"):
        flags.append("-DWCP_V2=1")
    if mode in ("probe-v3", "probe-v4", "probe-v5", "probe-v6"):
        flags.append("-DWCP_V3=1")
    if mode in ("probe-v4", "probe-v5", "probe-v6"):
        flags.append("-DWCP_V4=1")
    if mode in ("probe-v5", "probe-v6"):
        flags.append("-DWCP_V5=1")
    if mode == "probe-v6":
        flags.append("-DWCP_V6=1")
    if mode == "probe-v7c1":
        flags.extend(["-DWCP_V7C=1", "-fno-jump-tables"])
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
    if mode in ("adf", "adf2", "adfw", "adft", "adfc", "adfe"):
        record["module_image_sha256"] = MODULE_SHA
        record["expected_header_sha256"] = expected_hash
    if code_hash is not None:
        record["prehandler_sha256"] = code_hash
    (target_dir / "build.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"{mode}: built privately, {len(binding_data['hooks'])} hooks, SHA-256 {record['output_sha256']}")
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=(*MODES, "both", "all"), default="both")
    parser.add_argument("--module-image", type=Path, help="exact UGZZF X101A_D408 image, needed for adf/adf2/adfw/adft/adfc/adfe")
    parser.add_argument("--ie-config", type=Path, help="private JSON with Bluetooth address and IE fields; required for adfc/adfe")
    parser.add_argument("--clang", default=shutil.which("clang", path="/opt/homebrew/opt/llvm/bin") or "clang")
    args = parser.parse_args()
    output = args.output.expanduser().resolve()
    if output == ROOT or ROOT in output.parents:
        parser.error("--output must be outside this repository")
    if output.exists():
        parser.error("--output already exists; choose a new private directory")
    if args.mode in ("adf", "adf2", "adfw", "adft", "adfc", "adfe") and args.module_image is None:
        parser.error("--module-image is required for --mode adf/adf2/adfw/adft/adfc/adfe")
    if args.mode in ("adfc", "adfe") and args.ie_config is None:
        parser.error("--ie-config is required for --mode adfc/adfe")
    try:
        Image, arm_bl_decode, patch_image, link = upstream_modules(args.upstream.resolve())
        raw = args.binary.read_bytes()
        module_image = args.module_image.read_bytes() if args.mode in ("adf", "adf2", "adfw", "adft", "adfc", "adfe") else None
        if module_image is not None and (len(module_image) != 3751536 or sha256(module_image) != MODULE_SHA):
            raise ValueError("module image does not match UGZZF X101A_D408")
        os.umask(0o077)
        output.mkdir(mode=0o700, parents=True)
        modes = ("probe", "restore") if args.mode == "both" else \
                tuple(mode for mode in MODES if mode not in ("adf", "adf2", "adfw", "adft", "adfc", "adfe")) if args.mode == "all" else (args.mode,)
        for mode in modes:
            profile_path = PROFILE_ADFE if mode == "adfe" else \
                           PROFILE_ADF if mode in ("adf", "adf2", "adfw", "adft", "adfc") else \
                           PROFILE_WMM if mode == "wmm" else \
                           PROFILE_V7B2A if mode == "probe-v7b2a" else PROFILE_V7C1 if mode == "probe-v7c1" else PROFILE_V7B2 if mode == "probe-v7b2" else PROFILE_V7B1C if mode == "probe-v7b1c" else PROFILE_V7B1B if mode == "probe-v7b1b" else PROFILE_V7B1 if mode == "probe-v7b1" else PROFILE_V7A if mode == "probe-v7a" else PROFILE_V4 if mode in ("probe-v4", "probe-v5", "probe-v6") else PROFILE_V3 if mode == "probe-v3" else \
                           PROFILE_V2 if mode == "probe-v2" else PROFILE_V1
            profile = json.loads(profile_path.read_text(encoding="utf-8"))["wa"]
            selected_hooks = HOOKS_ADFE if mode == "adfe" else HOOKS_WMM if mode == "wmm" else \
                             HOOKS_V4 if mode in ("probe-v4", "probe-v5", "probe-v6", "probe-v7a", "probe-v7b1", "probe-v7b1b", "probe-v7b1c", "probe-v7b2", "probe-v7b2a", "probe-v7c1") else \
                             HOOKS_V2 if mode in ("probe-v2", "probe-v3") else HOOKS_V1
            binding_data = binding(raw, profile, selected_hooks, Image, arm_bl_decode)
            build(mode, raw, args.upstream.resolve(), output, args.clang,
                  binding_data, patch_image, link, module_image, args.ie_config)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
