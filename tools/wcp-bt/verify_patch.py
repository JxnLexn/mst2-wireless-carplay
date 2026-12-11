#!/usr/bin/env python3
"""Read-only structural check of an offline B2/C2/W/D/E build and its inputs."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

import capstone
from elftools.elf.elffile import ELFFile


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
SOURCE_ADF = ROOT / "tools/wcp-bt/wcp_adf.c"
SOURCE_ADF2 = ROOT / "tools/wcp-bt/wcp_adf2.c"
SOURCE_ADFW = ROOT / "tools/wcp-bt/wcp_adfw.c"
SOURCE_ADFT = ROOT / "tools/wcp-bt/wcp_adft.c"
SOURCE_ADFC = ROOT / "tools/wcp-bt/wcp_adfc.c"
SOURCE_ADFE = ROOT / "tools/wcp-bt/wcp_adfe.c"
SOURCE_BT = ROOT / "tools/wcp-bt/wcp_bt.c"
SOURCE_V7A = ROOT / "tools/wcp-bt/wcp_bt_v7a.c"
SOURCE_V7B1 = ROOT / "tools/wcp-bt/wcp_bt_v7b1.c"
SOURCE_V7B1B = ROOT / "tools/wcp-bt/wcp_bt_v7b1b.c"
SOURCE_V7B1C = ROOT / "tools/wcp-bt/wcp_bt_v7b1c.c"
SOURCE_V7C1 = ROOT / "tools/wcp-bt/wcp_bt_v7c1.c"
SOURCE_V7B2A = ROOT / "tools/wcp-bt/wcp_bt_v7b2a.c"
SOURCE_V7B2 = ROOT / "tools/wcp-bt/wcp_bt_v7b2.c"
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
HOOK_NAMES_V1 = {"WA_REGISTER_CALLBACKS": "waa_wa_entry", "WA_PARSE": "wcp_rx"}
HOOK_NAMES_V2 = {**HOOK_NAMES_V1, "WA_DISCONNECT_DEVICE": "wcp_disconnect"}
HOOK_NAMES_V4 = {**HOOK_NAMES_V2, "WA_CONNECT_DEVICE": "wcp_connect"}
HOOK_NAMES_WMM = {"WA_MEMCPY": "wcp_ap_edca"}
HOOK_NAMES_ADFE = {**HOOK_NAMES_V1, "WA_MEMCPY": "wcp_ap_hook"}


class VerificationError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise VerificationError(message)


def bl_target(word: int, address: int) -> int:
    require(word & 0xFF000000 == 0xEB000000, f"hook {address:#x} is not an ARM BL")
    offset = word & 0xFFFFFF
    if offset & 0x800000:
        offset -= 0x1000000
    return (address + 8 + offset * 4) & 0xFFFFFFFF


def verify(binary: Path, artifact_dir: Path, module_image: Path | None = None,
           ie_config: Path | None = None) -> None:
    record = json.loads((artifact_dir / "build.json").read_text(encoding="utf-8"))
    extended = record["mode"] in ("probe-v2", "probe-v3", "probe-v4", "probe-v5", "probe-v6", "probe-v7a", "probe-v7b1", "probe-v7b1b", "probe-v7b1c", "probe-v7b2", "probe-v7b2a", "probe-v7c1")
    require(record["mode"] in ("probe", "probe-v2", "probe-v3", "probe-v4", "probe-v5", "probe-v6", "probe-v7a", "probe-v7b1", "probe-v7b1b", "probe-v7b1c", "probe-v7b2", "probe-v7b2a", "probe-v7c1", "restore", "wmm", "adf", "adf2", "adfw", "adft", "adfc", "adfe"), "unknown build mode")
    profile_path = PROFILE_ADFE if record["mode"] == "adfe" else \
                   PROFILE_ADF if record["mode"] in ("adf", "adf2", "adfw", "adft", "adfc") else \
                   PROFILE_WMM if record["mode"] == "wmm" else \
                   PROFILE_V7B2A if record["mode"] == "probe-v7b2a" else PROFILE_V7C1 if record["mode"] == "probe-v7c1" else PROFILE_V7B2 if record["mode"] == "probe-v7b2" else PROFILE_V7B1C if record["mode"] == "probe-v7b1c" else PROFILE_V7B1B if record["mode"] == "probe-v7b1b" else PROFILE_V7B1 if record["mode"] == "probe-v7b1" else PROFILE_V7A if record["mode"] == "probe-v7a" else PROFILE_V4 if record["mode"] in ("probe-v4", "probe-v5", "probe-v6") else PROFILE_V3 if record["mode"] == "probe-v3" else \
                   PROFILE_V2 if extended else PROFILE_V1
    profile = json.loads(profile_path.read_text(encoding="utf-8"))["wa"]
    hook_names = HOOK_NAMES_ADFE if record["mode"] == "adfe" else HOOK_NAMES_WMM if record["mode"] == "wmm" else \
                 HOOK_NAMES_V4 if record["mode"] in ("probe-v4", "probe-v5", "probe-v6", "probe-v7a", "probe-v7b1", "probe-v7b1b", "probe-v7b1c", "probe-v7b2", "probe-v7b2a", "probe-v7c1") else HOOK_NAMES_V2 if extended else HOOK_NAMES_V1
    original = binary.read_bytes()
    patched_path = artifact_dir / "tsd.mibstd2.system.wirelessadapter.main"
    patched = patched_path.read_bytes()
    require(hashlib.sha256(original).hexdigest() == profile["sha256"], "original SHA-256 mismatch")
    require(record["input_sha256"] == profile["sha256"], "build record input mismatch")
    require(hashlib.sha256(patched).hexdigest() == record["output_sha256"], "patched SHA-256 mismatch")

    with binary.open("rb") as original_file, patched_path.open("rb") as patched_file:
        old_elf, new_elf = ELFFile(original_file), ELFFile(patched_file)
        old_segments, new_segments = list(old_elf.iter_segments()), list(new_elf.iter_segments())
        require(len(old_segments) == len(new_segments), "program-header count changed")
        changed = [i for i, (old, new) in enumerate(zip(old_segments, new_segments, strict=True))
                   if old.header != new.header]
        require(len(changed) == 1, "expected one reused program header")
        index = changed[0]
        old, new = old_segments[index], new_segments[index]
        require(old["p_type"] == "PT_NOTE" and new["p_type"] == "PT_LOAD",
                "expected a note-to-load header replacement")
        old_notes = [note["n_name"] for note in old.iter_notes()]
        require(old_notes == ["GNU"], "reused header was not the GNU note")
        new_notes = [note["n_name"] for segment in new_segments if segment["p_type"] == "PT_NOTE"
                     for note in segment.iter_notes()]
        require("QNX" in new_notes, "QNX note was lost")
        top = max(segment["p_vaddr"] + segment["p_memsz"] for segment in old_segments
                  if segment["p_type"] == "PT_LOAD")
        require(new["p_vaddr"] >= top and new["p_vaddr"] % 4096 == 0,
                "extension overlaps the original image")
        require(new["p_flags"] == 7 and new["p_filesz"] == new["p_memsz"],
                "extension must be RWX with no BSS")
        require(new["p_offset"] >= len(original), "extension overlaps the original file")
        extension = patched[new["p_offset"] : new["p_offset"] + new["p_filesz"]]
        require(len(extension) == new["p_filesz"], "truncated extension")
        base = new["p_vaddr"]

    with (artifact_dir / "wcp_bt.elf").open("rb") as linked_file:
        linked_elf = ELFFile(linked_file)
        symtab = linked_elf.get_section_by_name(".symtab")
        require(symtab is not None, "linked extension lacks symbols")
        symbols = {symbol.name: symbol["st_value"] for symbol in symtab.iter_symbols()
                   if symbol.name and symbol["st_value"]}

    expected_hooks = {int(hook["at"], 16): hook_names[hook["target"]]
                      for hook in profile["hooks"] if hook["target"] in hook_names}
    require(len(expected_hooks) == len(hook_names), "profile lacks required hook sites")
    require({h["runtime"] for h in record["hooks"]} == set(expected_hooks.values()),
            "build record hook set mismatch")
    executable = [segment for segment in old_segments if segment["p_type"] == "PT_LOAD"
                  and segment["p_flags"] & 1]
    require(len(executable) == 1, "expected one original executable segment")
    code = executable[0]
    hook_offsets = {address - code["p_vaddr"] + code["p_offset"]: address
                    for address in expected_hooks}
    header_offset = old_elf["e_phoff"] + index * old_elf["e_phentsize"]
    allowed = set(range(header_offset, header_offset + old_elf["e_phentsize"]))
    for offset in hook_offsets:
        allowed.update(range(offset, offset + 4))
    differences = {i for i in range(len(original)) if original[i] != patched[i]}
    require(differences <= allowed, "unrelated original bytes changed")
    for offset, address in hook_offsets.items():
        word = struct.unpack_from("<I", patched, offset)[0]
        require(bl_target(word, address) == symbols[expected_hooks[address]],
                f"hook {address:#x} targets the wrong extension function")

    functions = {int(value, 16): name for name, value in profile["functions"].items()}
    functions.update({int(value, 16): name for name, value in
                      profile.get("import_addresses", {}).items()})
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    md.detail = True
    instructions = list(md.disasm(extension, base))
    outside = []
    for instruction in instructions:
        if instruction.mnemonic in ("bl", "b", "blx") and instruction.operands and \
                instruction.operands[0].type == capstone.arm.ARM_OP_IMM:
            target = instruction.operands[0].imm
            if not (base <= target < base + len(extension) or target in functions):
                outside.append((instruction.address, target))
    require(not outside, f"direct branch outside extension/profile at {outside[0] if outside else ''}")

    # Clang may materialize absolute addresses with movw/movt pairs, sometimes
    # followed by an add/sub for a neighbouring stock function.
    words = {struct.unpack_from("<I", extension, offset)[0]
             for offset in range(0, len(extension) - 3, 4)}
    low: dict[int, int] = {}
    values: dict[int, int] = {}
    branch_targets = {instruction.operands[0].imm for instruction in instructions
                      if instruction.mnemonic.startswith("b") and instruction.operands and
                      instruction.operands[0].type == capstone.arm.ARM_OP_IMM}
    for instruction in instructions:
        if instruction.address in branch_targets:
            low.clear()
            values.clear()
        operands = instruction.operands
        if instruction.mnemonic in ("movw", "movt") and len(operands) == 2:
            register, immediate = operands[0].reg, operands[1].imm & 0xFFFF
            if instruction.mnemonic == "movw":
                low[register] = immediate
                values.pop(register, None)
            elif register in low:
                values[register] = (immediate << 16) | low.pop(register)
                words.add(values[register])
        elif instruction.mnemonic in ("add", "sub") and len(operands) == 3 and \
                operands[1].type == capstone.arm.ARM_OP_REG and operands[1].reg in values and \
                operands[2].type == capstone.arm.ARM_OP_IMM:
            delta = operands[2].imm if instruction.mnemonic == "add" else -operands[2].imm
            values[operands[0].reg] = (values[operands[1].reg] + delta) & 0xFFFFFFFF
            words.add(values[operands[0].reg])
            low.pop(operands[0].reg, None)
        else:
            # A load or another instruction may overwrite a register after
            # movw/movt. Do not carry its old constant into a later add/sub.
            _, written = instruction.regs_access()
            for register in written:
                low.pop(register, None)
                values.pop(register, None)
        if instruction.mnemonic in ("b", "bx") or \
                (instruction.mnemonic in ("pop", "ldm") and "pc" in instruction.op_str):
            low.clear()
            values.clear()
    lowest = min(segment["p_vaddr"] for segment in old_segments
                 if segment["p_type"] == "PT_LOAD")
    stock_refs = {word for word in words if lowest <= word < base}
    require(stock_refs <= set(functions),
            f"absolute references outside profile: {sorted(stock_refs - set(functions))[:3]}")
    if record["mode"] in ("probe-v4", "probe-v5", "probe-v6"):
        source = SOURCE_BT.read_bytes()
        require(hashlib.sha256(source).hexdigest() == record["source_sha256"],
                "V4/V5 source differs from the build record")
        require({hook["at"] for hook in record["hooks"]} ==
                {"0x15db50", "0x15db78", "0x1679d4", "0x167de0"} and
                {hook["runtime"] for hook in record["hooks"]} ==
                {"wcp_disconnect", "wcp_connect", "wcp_rx", "waa_wa_entry"},
                "V4/V5 needs exactly the registration, receive, disconnect, and connect hooks")
        require("wcp_connect" in symbols and "uuid_cb" not in symbols and
                "send_uuid_set" not in symbols and b"UUID set request" not in extension,
                "V4/V5 must use outgoing SPP without changing the local UUID")
        require(b"#define OUT_MAX 3u" in source and b"#define OUT_GAP_MS 20000u" in source and
                b"((connect_fn)WA_CONNECT_DEVICE)(device_manager, r1, address, function, instance);" in source and
                b"g_hfp_up" in source and b"same_as_hfp(address)" in source,
                "V4/V5 outgoing SPP gate differs from the reviewed bounded source")
        require(b"0x6205" not in extension and b"WCP_SPP_UUID_SET_REQ" not in extension,
                "V4/V5 unexpectedly registers the old UUID command")
        if record["mode"] == "probe-v4":
            require(b"((connect_fn)WA_CONNECT_DEVICE)(device_manager, FUNCTION_SPP, address, FUNCTION_SPP, 0);" in source,
                    "V4 source lacks the second outgoing SPP request")
        else:
            require(b"#define FUNCTION_MSG 0x400u" in source and
                    b"function == FUNCTION_MSG" in source and b"r1 = FUNCTION_SPP;" in source and
                    b"function = FUNCTION_SPP;" in source and b"instance = 0;" in source,
                    "V5 source lacks the bounded message-to-SPP substitution")
            start = symbols["wcp_connect"]
            end = min((value for value in symbols.values() if value > start),
                      default=base + len(extension))
            body = list(md.disasm(extension[start - base:end - base], start))
            require(any(ins.mnemonic == "cmp" and len(ins.operands) == 2 and
                        ins.operands[1].type == capstone.arm.ARM_OP_IMM and
                        ins.operands[1].imm == 0x400 for ins in body),
                    "V5 connect hook lacks the message-profile comparison")
            loads = [(index, ins.operands[0].reg) for index, ins in enumerate(body)
                     if ins.mnemonic == "movw" and len(ins.operands) == 2 and
                     ins.operands[1].type == capstone.arm.ARM_OP_IMM and
                     ins.operands[1].imm == 0xBE28]
            require(len(loads) == 1, "V5 connect hook must load ConnectDevice once")
            index, register = loads[0]
            require(any(ins.mnemonic == "movt" and len(ins.operands) == 2 and
                        ins.operands[0].reg == register and
                        ins.operands[1].type == capstone.arm.ARM_OP_IMM and
                        ins.operands[1].imm == 0x15 for ins in body[index + 1:index + 5]) and
                    any(ins.mnemonic == "blx" and len(ins.operands) == 1 and
                        ins.operands[0].reg == register for ins in body[index + 1:index + 8]),
                    "V5 connect hook lacks one call to the recorded stock function")
        if record["mode"] == "probe-v6":
            detect = bytes.fromhex("ff550200ee10")
            syn = bytes.fromhex("ff5a001d80240000e60101100007d000161e01010002020101030201d5")
            require(extension.count(detect) == 1 and extension.count(syn) == 1 and
                    len(syn) == 29 and sum(syn[:9]) % 256 == 0 and
                    sum(syn[9:]) % 256 == 0 and syn[5] == 0x24,
                    "V6 must contain one valid detection and one valid link SYN")
            require(b"#define SYN_RETRY_MS 2000u" in source and
                    b"data[6] != SYN_PSN" in source and b"g_pending = PEND_ACK;" in source and
                    b"g_ack[6] = data[5];" in source,
                    "V6 staged ACK path differs from the reviewed source")
    if record["mode"] == "probe-v7a":
        source = SOURCE_V7A.read_bytes()
        require(hashlib.sha256(source).hexdigest() == record["source_sha256"],
                "V7a source differs from the build record")
        require({hook["at"] for hook in record["hooks"]} ==
                {"0x15db50", "0x15db78", "0x1679d4", "0x167de0"},
                "V7a requires exactly four reviewed hook sites")
        require(b"/tsd/etc/sal/carplay/iap2.cfg" in extension and
                b"#define CFG_READ_MAX 65536u" in source and
                b"((open_fn)WA_OPEN)(CFG_PATH, 0 )" in source and
                b"((read_fn)WA_READ)" in source and
                b"((close_fn)WA_CLOSE)" in source,
                "V7a installed-configuration read path changed")
        require(b"#define OUT_MAX 3u" in source and
                b"#define MAX_SENDS 40u" in source and
                b"#define DATA_TRIES 3u" in source and
                b"#define ID_MAX 2u" in source and
                b"#define RX_MAX 1024u" in source and
                b"#define CFG_PATH" in source,
                "V7a probe limits changed")
        require(b"IdentificationAccepted (0x1D02)" in extension and
                b"RequestAuthenticationCertificate (0xAA00)" in extension and
                b"V7a sends no certificate" in extension and
                b"WCP_SPP_UUID_SET_REQ" not in extension,
                "V7a observation boundary or UUID behavior changed")
    if record["mode"] in ("probe-v7b1", "probe-v7b1b", "probe-v7b1c"):
        is_b1b = record["mode"] == "probe-v7b1b"
        is_b1c = record["mode"] == "probe-v7b1c"
        source = (SOURCE_V7B1C if is_b1c else SOURCE_V7B1B if is_b1b else SOURCE_V7B1).read_bytes()
        require(hashlib.sha256(source).hexdigest() == record["source_sha256"],
                "V7b-1 source differs from the build record")
        require({hook["at"] for hook in record["hooks"]} ==
                {"0x15db50", "0x15db78", "0x1679d4", "0x167de0"},
                "V7b-1 requires exactly four reviewed hook sites")
        require(extension.count(b"/tsd/etc/sal/carplay/iap2.cfg") == 1 and
                extension.count(b"/dev/i2c99") == 1 and
                b"#define CHIP_BUDGET_MS 3000u" in source and
                b"#define CHIP_TRIES 200u" in source and
                b"#define CHIP_DELAY_MS 500u" in source,
                "V7b-1 paths or bounds changed")
        steps = [(4, 0x00, 1), (2, 0x30, 1), (1280, 0x31, 2),
                 (4, 0x04, 1), (22, 0x20, 3), (1, 0x10, 3),
                 (1, 0x10, 1), (2, 0x11, 1), (128, 0x12, 2)]
        table = b"".join(struct.pack("<HBB", *step) for step in steps)
        require(extension.count(table) == 1 and
                extension.count(bytes([0, 20]) + b"WCP V7b-1 Test 00001") == 1,
                "V7b-1 register plan or synthetic challenge changed")
        require(all(f"#define {name} {value}".encode() in source for name, value in
                    (("DCMD_I2C_SEND", "0x80100505u"),
                     ("DCMD_I2C_SENDRECV", "0xC0140507u") if is_b1c else
                     ("DCMD_I2C_RECV", "0xC0100506u"),
                     ("DCMD_I2C_LOCK", "0x508u"),
                     ("DCMD_I2C_UNLOCK", "0x509u"))) and
                (b"DCMD_I2C_RECV" not in source if is_b1c else
                 b"DCMD_I2C_SENDRECV" not in source) and
                (b"DCMD_I2C_SET_BUS_SPEED" in source if is_b1b or is_b1c else
                 b"DCMD_I2C_SET_BUS_SPEED" not in source),
                "V7b-1 device-command scope changed")
        if is_b1b or is_b1c:
            require(b"#define DCMD_I2C_SET_BUS_SPEED 0x80040502u" in source and
                    b"#define CHIP_SPEED 50000u" in source and
                    b"#define CHIP_PROBE_TRIES 20u" in source and
                    b"#define CHIP_RUNS 3u" in source,
                    "V7b-1b speed comparison or run limit changed")
        require(b"RequestAuthenticationCertificate (0xAA00)" in extension and
                (b"V7b-1c sends no certificate" if is_b1c else
                 b"V7b-1b sends no certificate" if is_b1b else
                 b"V7b-1 sends no certificate") in extension and
                b"WCP_SPP_UUID_SET_REQ" not in extension,
                "V7b-1 observation boundary changed")
    if record["mode"] == "probe-v7b2":
        source = SOURCE_V7B2.read_bytes()
        require(hashlib.sha256(source).hexdigest() == record["source_sha256"],
                "V7b-2 source differs from the build record")
        require({hook["at"] for hook in record["hooks"]} ==
                {"0x15db50", "0x15db78", "0x1679d4", "0x167de0"},
                "V7b-2 requires exactly four reviewed hook sites")
        require(extension.count(b"/tsd/etc/sal/carplay/iap2.cfg") == 1 and
                extension.count(b"/dev/i2c99") == 1 and
                b"WCP V7b-1 Test" not in extension,
                "V7b-2 paths or challenge boundary changed")
        require(all(f"#define {name} {value}".encode() in source for name, value in
                    (("DCMD_I2C_SEND", "0x80100505u"),
                     ("DCMD_I2C_SENDRECV", "0xC0140507u"),
                     ("DCMD_I2C_SET_BUS_SPEED", "0x80040502u"),
                     ("CHIP_SPEED", "50000u"),
                     ("CHIP_JOBS", "6u"),
                     ("SIGN_MAX", "2u"),
                     ("CHAL_LEN", "20u"),
                     ("PKT_MAX", "1344u"))) and
                b"DCMD_I2C_RECV" not in source,
                "V7b-2 device commands or bounds changed")
        require(source.count(b"chip_write(fd, 0x20,") == 1 and
                source.count(b"chip_write(fd, 0x10,") == 1 and
                source.count(b"chip_read_long(fd, 0x31,") == 1 and
                source.count(b"chip_read_long(fd, 0x12,") == 1,
                "V7b-2 chip register operations changed")
        require(b"send AuthenticationCertificate (0xAA01" in extension and
                b"send AuthenticationResponse (0xAA03" in extension and
                b"AuthenticationSucceeded (0xAA05)" in extension and
                b"WCP_SPP_UUID_SET_REQ" not in extension,
                "V7b-2 authentication message path changed")
    if record["mode"] == "probe-v7b2a":
        source = SOURCE_V7B2A.read_bytes()
        require(hashlib.sha256(source).hexdigest() == record["source_sha256"],
                "V7b-2a source differs from the build record")
        require({hook["at"] for hook in record["hooks"]} ==
                {"0x15db50", "0x15db78", "0x1679d4", "0x167de0"},
                "V7b-2a requires exactly four reviewed hook sites")
        require(b"#define TX_WAIT_MS 2000u" in source and
                b"#define TX_CHUNK 667u" in source and
                b"/dev/i2c99" in extension and
                b"WCP_SPP_UUID_SET_REQ" not in extension,
                "V7b-2a send sequencing or input path changed")
    if record["mode"] == "probe-v7c1":
        source = SOURCE_V7C1.read_bytes()
        require(hashlib.sha256(source).hexdigest() == record["source_sha256"],
                "V7c-1 source differs from the build record")
        require({hook["at"] for hook in record["hooks"]} ==
                {"0x15db50", "0x15db78", "0x1679d4", "0x167de0"},
                "V7c-1 requires exactly four reviewed hook sites")
        require(b"/tsd/etc/sal/carplay/iap2.cfg" in extension and
                b"/dev/i2c99" in extension and
                b"WCP V7b-1 Test" not in extension and
                b"demo-password" not in extension,
                "V7c-1 paths or synthetic data changed")
        require(b"#define MAX_SENDS 80u" in source and
                b"DeviceTransportIdentifierNotification (0x4E0E)" in extension and
                b"AccessoryWiFiConfigurationInformation (0x5703)" in extension and
                b"AuthenticationSucceeded (0xAA05)" in extension and
                b"WCP_SPP_UUID_SET_REQ" not in extension,
                "V7c-1 message path or bounds changed")
    if record["mode"] in ("adf", "adf2", "adfw", "adft", "adfc", "adfe"):
        mode = record["mode"]
        require(module_image is not None, f"--module-image is required for {mode} verification")
        image = module_image.read_bytes()
        require(len(image) == 3751536 and hashlib.sha256(image).hexdigest() == MODULE_SHA,
                "module image does not match UGZZF X101A_D408")
        require(record.get("module_image_sha256") == MODULE_SHA, "build record module hash mismatch")
        header_bytes = (artifact_dir / ("adfe_expected.h" if mode == "adfe" else
                                        "adfc_expected.h" if mode == "adfc" else
                                        "adft_expected.h" if mode == "adft" else
                                        "adfw_expected.h" if mode == "adfw" else
                                        "adf2_expected.h" if mode == "adf2" else "adf_expected.h")).read_bytes()
        require(hashlib.sha256(header_bytes).hexdigest() == record.get("expected_header_sha256"),
                "expected-header hash mismatch")
        header = header_bytes.decode("ascii")
        for name, address, length in (ADFE_WINDOWS if mode == "adfe" else
                                      ADFC_WINDOWS if mode == "adfc" else
                                      ADFT_WINDOWS if mode == "adft" else
                                      ADFW_WINDOWS if mode == "adfw" else
                                      ADF2_WINDOWS if mode == "adf2" else ADF_WINDOWS):
            match = re.search(r"static const uint8_t " + name + r"\[" + str(length) +
                              r"\] = \{([^}]+)\};", header)
            require(match is not None, f"missing expected window {name}")
            values = bytes(int(value, 16) for value in re.findall(r"0x([0-9a-f]{2})", match.group(1)))
            expected = image[address - MODULE_BASE:address - MODULE_BASE + length]
            require(len(values) == length and values == expected, f"window {name} differs from image")
            require(values in extension, f"window {name} absent from extension")
        source = (SOURCE_ADFE if mode == "adfe" else SOURCE_ADFC if mode == "adfc" else SOURCE_ADFT if mode == "adft" else SOURCE_ADFW if mode == "adfw" else
                  SOURCE_ADF2 if mode == "adf2" else SOURCE_ADF).read_bytes()
        require(hashlib.sha256(source).hexdigest() == record["source_sha256"],
                f"{mode} source differs from build record")
        require(source.count(b"BuildAndQueueMessage(") == (2 if mode in ("adfw", "adfc", "adfe") else 1) and
                b"BuildAndQueueMessage(hl, OPC_ADF0," in source and
                b"#define OPC_ADF0 0xadf0u" in source and
                (mode not in ("adfw", "adfc", "adfe") or b"BuildAndQueueMessage(hl, OPC_ADF4," in source),
                f"{mode} source has an unexpected HIF send path")
        if mode == "adf2":
            expected = [(0x1c110178, 64, 1, 1, 0x1838F1B8),
                        (0x3c110178, 64, 1, 1, 0x1838F1B8),
                        (0x1c1243ec, 124, 2, 7, 0x183A342C),
                        (0x1c11d3d8, 64, 2, 1, 0x1839C418),
                        (0x1c0e2b10, 16, 3, 1, None)]
            expected += [(0x3c124c00, 256, 4, 7, None)]
            expected += [(0x3c126000 + 0x100 * i, 256, 4, 7, None) for i in range(16)]
            expected += [(0x3c128000, 256, 4, 7, None),
                         (0x3c129f00, 256, 4, 7, None),
                         (0x3c13f000, 256, 4, 7, None)]
            entry_size = 12
            hit = next((offset for offset in range(0, len(extension) - entry_size * len(expected) + 1, 4)
                        if all(struct.unpack_from("<IHBB", extension, offset + entry_size * index)
                               == item[:4] for index, item in enumerate(expected))), None)
            require(hit is not None, "E0 read list differs from the 25 planned windows")
            if hit is not None:
                for index, (address, length, kind, rounds, source_address) in enumerate(expected):
                    pointer = struct.unpack_from("<I", extension, hit + entry_size * index + 8)[0]
                    if source_address is None:
                        require(pointer == 0, f"E0 window {index + 1} has an unexpected expectation")
                    else:
                        data = image[source_address - MODULE_BASE:source_address - MODULE_BASE + length]
                        require(base <= pointer and pointer + length <= base + len(extension) and
                                extension[pointer - base:pointer - base + length] == data,
                                f"E0 expected bytes differ for window {index + 1}")
                    if kind == 4:
                        require((0x3c124b30 <= address and address + length <= 0x3c12a000) or
                                (0x3c13e250 <= address and address + length <= 0x3c140000),
                                f"E0 candidate window {index + 1} is outside the uncached range")
                    require(length <= 256, f"E0 window {index + 1} exceeds the read limit")
                require(expected[:2][0][0] == 0x1c110178 and expected[:2][1][0] == 0x3c110178,
                        "E0 must compare cached and uncached dispatcher first")
        if mode == "adfw":
            target, pattern_a, pattern_b = 0x3c126000, 0xc35a3ca5, 0x3ca5c35a
            expected = [(0x1c110178, 64, 1, 1, 0, 1, 0x1838F1B8),
                        (0x3c110178, 64, 1, 1, 0, 1, 0x1838F1B8),
                        (target, 256, 1, 2, 0, 1, None),
                        (target, 4, 2, 0, 1, 1, None),
                        (target, 256, 1, 3, 0, 1, None),
                        (target, 4, 2, 0, 2, 1, None),
                        (target, 256, 1, 4, 0, 1, None),
                        (target, 4, 2, 0, 3, 1, None),
                        (target, 256, 1, 5, 0, 1, None),
                        (0x1c1243ec, 124, 1, 1, 0, 1, 0x183A342C),
                        (target, 256, 1, 5, 0, 2, None),
                        (0x1c1243ec, 124, 1, 1, 0, 2, 0x183A342C)]
            stride = 16
            hit = next((offset for offset in range(0, len(extension) - stride * len(expected) + 1, 4)
                        if all(struct.unpack_from("<IHBBBBH", extension, offset + stride * index)
                               == item[:6] + (0,) for index, item in enumerate(expected))), None)
            require(hit is not None, "E1 step list differs from the 12 planned operations")
            if hit is not None:
                for index, (address, length, op, check, value, round_no, flash) in enumerate(expected):
                    pointer = struct.unpack_from("<I", extension, hit + stride * index + 12)[0]
                    if flash is None:
                        require(pointer == 0, f"E1 step {index + 1} has an unexpected expected-byte pointer")
                    else:
                        data = image[flash - MODULE_BASE:flash - MODULE_BASE + length]
                        require(base <= pointer and pointer + length <= base + len(extension) and
                                extension[pointer - base:pointer - base + length] == data,
                                f"E1 expected bytes differ for step {index + 1}")
                    if op == 2:
                        require(address == target and length == 4 and round_no == 1,
                                f"E1 step {index + 1} writes outside the one aligned word")
                    else:
                        require(length <= 256, f"E1 step {index + 1} exceeds the read limit")
                require([index for index, item in enumerate(expected) if item[2] == 2] == [3, 5, 7],
                        "E1 writes must follow baseline reads and precede immediate full-window rereads")
                require(expected[7][4] == 3 and all(item[2] == 1 for item in expected[8:]),
                        "E1 final write restores the saved word; round 2 contains reads only")
            require(pattern_b == (~pattern_a & 0xFFFFFFFF) and len(set(pattern_a.to_bytes(4, 'big'))) == 4,
                    "E1 patterns must be complementary with distinguishable byte order")
            require(pattern_a in words and pattern_b in words, "E1 patterns absent from the extension")
            immediates = {instruction.operands[1].imm & 0xFFFFFFFF
                          for instruction in instructions
                          if instruction.mnemonic in ("mov", "movw") and len(instruction.operands) == 2 and
                          instruction.operands[1].type == capstone.arm.ARM_OP_IMM}
            debug_codes = {value for value in words | immediates if 0xad00 <= value <= 0xadff}
            require(debug_codes <= {0xadf0, 0xadf4} and {0xadf0, 0xadf4} <= debug_codes,
                    f"E1 contains unexpected debug opcodes: {sorted(hex(v) for v in debug_codes)}")
        if mode == "adft":
            expected = [(0x1c110178, 64, 1, 1, 0x1838F1B8),
                        (0x1c04feb8, 32, 2, 1, None),
                        (0x1c04feb8, 32, 2, 1, None),
                        (0x1c04feb8, 32, 2, 2, None),
                        (0x1c04feb8, 32, 2, 3, None)]
            stride = 12
            hit = next((offset for offset in range(0, len(extension) - stride * len(expected) + 1, 4)
                        if all(struct.unpack_from("<IHBB", extension, offset + stride * index) == item[:4]
                               for index, item in enumerate(expected))), None)
            require(hit is not None, "O8 read list differs from the five planned windows")
            if hit is not None:
                for index, (address, length, kind, round_no, flash) in enumerate(expected):
                    pointer = struct.unpack_from("<I", extension, hit + stride * index + 8)[0]
                    if flash is None:
                        require(pointer == 0, f"O8 time read {index + 1} has an unexpected expectation")
                    else:
                        data = image[flash - MODULE_BASE:flash - MODULE_BASE + length]
                        require(base <= pointer and pointer + length <= base + len(extension) and
                                extension[pointer - base:pointer - base + length] == data,
                                "O8 dispatcher expectation differs from image")
                require(all(address < 0x3c000000 for address, *_ in expected),
                        "O8 must read cached addresses only")
            immediates = {instruction.operands[1].imm & 0xFFFFFFFF
                          for instruction in instructions
                          if instruction.mnemonic in ("mov", "movw") and len(instruction.operands) == 2 and
                          instruction.operands[1].type == capstone.arm.ARM_OP_IMM}
            debug_codes = {value for value in words | immediates if 0xad00 <= value <= 0xadff}
            require(debug_codes <= {0xadf0} and 0xadf0 in debug_codes,
                    f"O8 contains unexpected debug opcodes: {sorted(hex(v) for v in debug_codes)}")
        if mode == "adfc":
            require(ie_config is not None, "--ie-config is required for E2 verification")
            import ieh
            generated, _, _ = ieh.build(ieh.load_ie(ie_config))
            require(len(generated) == 672 and record.get("prehandler_sha256") == hashlib.sha256(generated).hexdigest(),
                    "E2 generated pre-handler differs from build record")
            match = re.search(r"static const uint8_t ADFC_CODE\[672\] = \{([^}]+)\};", header)
            require(match is not None, "E2 code declaration missing")
            code_bytes = bytes(int(value, 16) for value in re.findall(r"0x([0-9a-f]{2})", match.group(1)))
            require(code_bytes == generated and generated in extension,
                    "E2 generated code differs from compiled extension")
            expected = [(0x1c110178, 64, 1, 1, 1), (0x3c110178, 64, 1, 1, 1),
                        (0x1c1243ec, 124, 1, 1, 1),
                        (0x3c126000, 256, 1, 2, 1), (0x3c126100, 256, 1, 2, 1),
                        (0x3c126200, 256, 1, 2, 1),
                        (0x3c126000, 672, 2, 0, 1),
                        (0x3c126000, 256, 1, 3, 1), (0x3c126100, 256, 1, 3, 1),
                        (0x3c126200, 256, 1, 3, 1),
                        (0x1c1243ec, 124, 1, 1, 1),
                        (0x3c126000, 256, 1, 3, 2), (0x3c126100, 256, 1, 3, 2),
                        (0x3c126200, 256, 1, 3, 2),
                        (0x1c1243ec, 124, 1, 1, 2)]
            stride = 16
            hit = next((offset for offset in range(0, len(extension) - stride * len(expected) + 1, 4)
                        if all(struct.unpack_from("<IHBBB", extension, offset + stride * index) == item
                               for index, item in enumerate(expected))), None)
            require(hit is not None, "E2 step list differs from the planned 15 steps")
            if hit is not None:
                for index, item in enumerate(expected):
                    pointer = struct.unpack_from("<I", extension, hit + stride * index + 12)[0]
                    name = "ADFC_EXP_DISP" if index < 2 else "ADFC_EXP_TAB" if index in (2, 10, 14) else None
                    if index == 6:
                        require(base <= pointer and extension[pointer - base:pointer - base + 672] == generated,
                                "E2 write step does not use the generated code")
                    elif name:
                        length = item[1]
                        flash = 0x1838F1B8 if name == "ADFC_EXP_DISP" else 0x183A342C
                        data = image[flash - MODULE_BASE:flash - MODULE_BASE + length]
                        require(base <= pointer and extension[pointer - base:pointer - base + length] == data,
                                f"E2 expected read {index + 1} differs from module image")
                    else:
                        require(pointer == 0, f"E2 step {index + 1} unexpectedly carries data")
            require(source.count(b"BuildAndQueueMessage(hl, OPC_ADF4,") == 1 and
                    b"#define TARGET 0x3c126000u" in source and
                    b"#define ROUND2_S 300u" in source,
                    "E2 write path or timing differs from reviewed source")
        if mode == "adfe":
            require(ie_config is not None, "--ie-config is required for E3 verification")
            import ieh
            generated, _, layout = ieh.build(ieh.load_ie(ie_config))
            require(len(generated) == 672 and record.get("prehandler_sha256") == hashlib.sha256(generated).hexdigest(),
                    "E3 generated pre-handler differs from build record")
            match = re.search(r"static const uint8_t ADFE_CODE\[672\] = \{([^}]+)\};", header)
            require(match is not None, "E3 code declaration missing")
            code_bytes = bytes(int(value, 16) for value in re.findall(r"0x([0-9a-f]{2})", match.group(1)))
            require(code_bytes == generated and generated in extension,
                    "E3 generated code differs from compiled extension")
            count_offset = layout["cnt"] - ieh.BASE
            require(f"#define ADFE_CNT_OFF 0x{count_offset:x}u" in header and
                    f"#define ADFE_CNT_N {len(ieh.COUNTERS)}u" in header and
                    len(ieh.COUNTERS) == 6 and count_offset == 0x23c,
                    "E3 counter location differs from pre-handler")
            target, table, entry, original_entry = 0x3c126000, 0x1c1243ec, 0x1c1243f0, 0x1c11d3d8
            image_entry = struct.unpack_from(">I", image, 0x183A342C + 4 - MODULE_BASE)[0]
            require(image_entry == original_entry and
                    struct.unpack_from(">I", generated, layout["l_orig"] - ieh.BASE)[0] == original_entry,
                    "E3 restore value differs from module image or pre-handler")
            expected = [(0x1c110178, 64, 1, 1, 1, 0x1838F1B8, 0),
                        (0x3c110178, 64, 1, 1, 1, 0x1838F1B8, 0),
                        (table, 124, 1, 1, 1, 0x183A342C, 0)] + \
                       [(target + 256 * k, 256, 1, 2, 1, None, 0) for k in range(3)] + \
                       [(target, 672, 2, 0, 1, "code", 0)] + \
                       [(target + 256 * k, 256, 1, 3, 1, None, 0) for k in range(3)] + \
                       [(table, 124, 1, 1, 1, 0x183A342C, 0),
                        (entry, 4, 3, 0, 2, None, target),
                        (table, 124, 1, 4, 3, 0x183A342C, 0)] + \
                       [(target + 256 * k, 256, 1, 5, 3, None, 0) for k in range(3)] + \
                       [(entry, 4, 3, 0, 4, None, original_entry),
                        (table, 124, 1, 1, 4, 0x183A342C, 0)]
            stride = 20
            hit = next((offset for offset in range(0, len(extension) - stride * len(expected) + 1, 4)
                        if all(struct.unpack_from("<IHBBBBH", extension, offset + stride * index) == item[:5] + (0, 0)
                               and struct.unpack_from("<I", extension, offset + stride * index + 16)[0] == item[6]
                               for index, item in enumerate(expected))), None)
            require(hit is not None, "E3 step list differs from the planned 18 steps")
            if hit is not None:
                for index, (_, length, _, _, _, source_address, _) in enumerate(expected):
                    pointer = struct.unpack_from("<I", extension, hit + stride * index + 12)[0]
                    if source_address is None:
                        require(pointer == 0, f"E3 step {index + 1} has unexpected expected bytes")
                    else:
                        data = generated if source_address == "code" else \
                               image[source_address - MODULE_BASE:source_address - MODULE_BASE + length]
                        require(base <= pointer and extension[pointer - base:pointer - base + length] == data,
                                f"E3 step {index + 1} expected bytes differ")
            require(struct.pack("<6H", 0, 60, 300, 900, 1800, 3600) in extension,
                    "E3 live-check schedule differs")
            require({hook["at"] for hook in record["hooks"]} == {"0x155814", "0x1679d4", "0x167de0"} and
                    {hook["runtime"] for hook in record["hooks"]} == {"wcp_ap_hook", "wcp_rx", "waa_wa_entry"},
                    "E3 must contain exactly the registration, receive, and AP-start hooks")
            require(source.count(b"BuildAndQueueMessage(hl, OPC_ADF4,") == 1 and
                    b"#define ENTRY 0x1c1243f0u" in source and
                    b"#define ENTRY_NEW TARGET" in source and
                    b"__sync_bool_compare_and_swap(&g_state, READY, BUSY)" in source and
                    b"#define AP_MSG_FROM_DST 0xacu" in source and
                    b"#define AP_COPY_LEN 8u" in source,
                    "E3 fixed entry path or AP-start guard differs")
            immediates = {instruction.operands[1].imm & 0xFFFFFFFF
                          for instruction in instructions
                          if instruction.mnemonic in ("mov", "movw", "cmp") and len(instruction.operands) == 2 and
                          instruction.operands[1].type == capstone.arm.ARM_OP_IMM}
            debug_codes = {value for value in words | immediates
                           if 0xad00 <= value <= 0xadff or 0xa0f0 <= value <= 0xa0ff}
            require(debug_codes == {0xadf0, 0xadf4, 0xa0fe},
                    f"E3 has unexpected debug/error opcodes: {sorted(hex(v) for v in debug_codes)}")
    if record["mode"] == "wmm":
        require(b"WCP_BT: WMM AP start" in extension, "WMM hook marker missing")
    else:
        require(b"17, 13 data" in extension and b"18, 14" not in extension,
                "wrong HIF parameter type schema")
        if record["mode"] in ("adfw", "adfc", "adfe"):
            require(b"(4 address, 4 value)" in extension and b"(2 status)" in extension,
                    "E1 write request/reply schemas missing")
    print("Original SHA-256: match")
    print("Program headers: one GNU note reused; QNX note preserved")
    print(f"Original-byte changes: {len(differences)}, limited to header and {len(hook_names)} hooks")
    print("Extension calls: inside extension or selected P0254 profile")
    print("WMM hook: expected marker" if record["mode"] == "wmm" else
          "HIF schema and module windows: P0254 memory probe" if record["mode"] in ("adf", "adf2", "adfw", "adft", "adfc", "adfe") else
          "HIF schema: P0254 type codes")
    print("Overall: pass")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--module-image", type=Path, help="exact UGZZF image; required for adf/adf2/adfw/adft/adfc/adfe")
    parser.add_argument("--ie-config", type=Path, help="same private JSON used for the E2/E3 build")
    args = parser.parse_args()
    try:
        verify(args.binary, args.artifact_dir, args.module_image, args.ie_config)
    except (OSError, KeyError, ValueError, IndexError, struct.error) as error:
        print(f"Verification failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
