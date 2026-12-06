#!/usr/bin/env python3
"""Read-only checks for the exact ARM ELF described by a B1 adapter profile."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path


class CheckError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CheckError(message)


def region(data: bytes, offset: int, size: int) -> bytes:
    require(offset >= 0 and size >= 0 and offset + size <= len(data), "truncated ELF region")
    return data[offset : offset + size]


def cstring(data: bytes, offset: int) -> str:
    require(0 <= offset < len(data), "invalid string offset")
    end = data.find(b"\0", offset)
    require(end >= 0, "unterminated ELF string")
    return data[offset:end].decode("ascii")


def elf_sections(data: bytes) -> tuple[list[dict[str, int | str]], dict[str, dict[str, int | str]]]:
    require(len(data) >= 52 and data[:4] == b"\x7fELF", "not an ELF file")
    require(data[4:6] == b"\x01\x01", "expected little-endian ELF32")
    header = struct.unpack_from("<HHIIIIIHHHHHH", data, 16)
    require(header[1] == 40, "expected ARM ELF")
    shoff, shentsize, shnum, shstrndx = header[5], header[10], header[11], header[12]
    require(shentsize >= 40 and shnum > 0 and shstrndx < shnum, "invalid section table")
    region(data, shoff, shentsize * shnum)
    sections: list[dict[str, int | str]] = []
    for index in range(shnum):
        fields = struct.unpack_from("<IIIIIIIIII", data, shoff + index * shentsize)
        sections.append(dict(zip(
            ("name_offset", "type", "flags", "addr", "offset", "size", "link", "info", "align", "entsize"),
            fields,
            strict=True,
        )))
    names_section = sections[shstrndx]
    names = region(data, int(names_section["offset"]), int(names_section["size"]))
    by_name: dict[str, dict[str, int | str]] = {}
    for section in sections:
        name = cstring(names, int(section["name_offset"]))
        section["name"] = name
        by_name[name] = section
    return sections, by_name


def section_data(data: bytes, section: dict[str, int | str]) -> bytes:
    return region(data, int(section["offset"]), int(section["size"]))


def function_starts(data: bytes, exidx: dict[str, int | str]) -> set[int]:
    entries = section_data(data, exidx)
    require(len(entries) % 8 == 0, "invalid .ARM.exidx length")
    starts = set()
    for offset in range(0, len(entries), 8):
        displacement = struct.unpack_from("<I", entries, offset)[0] & 0x7FFFFFFF
        if displacement & 0x40000000:
            displacement -= 0x80000000
        starts.add((int(exidx["addr"]) + offset + displacement) & 0xFFFFFFFF)
    return starts


def plt_imports(data: bytes, sections: list[dict[str, int | str]],
                by_name: dict[str, dict[str, int | str]]) -> dict[str, int]:
    rel = by_name[".rel.plt"]
    plt = by_name[".plt"]
    symtab = sections[int(rel["link"])]
    strtab = sections[int(symtab["link"])]
    rel_data, symbols, strings = (
        section_data(data, rel), section_data(data, symtab), section_data(data, strtab)
    )
    require(len(rel_data) % 8 == 0 and len(symbols) % 16 == 0, "invalid dynamic symbols")
    imports: dict[str, int] = {}
    for index in range(len(rel_data) // 8):
        _, info = struct.unpack_from("<II", rel_data, index * 8)
        require(info & 0xFF == 22, "unexpected ARM PLT relocation")
        symbol_index = info >> 8
        require(symbol_index * 16 + 16 <= len(symbols), "invalid PLT symbol index")
        name_offset = struct.unpack_from("<I", symbols, symbol_index * 16)[0]
        name = cstring(strings, name_offset)
        require(name not in imports, "duplicate PLT symbol")
        imports[name] = int(plt["addr"]) + 20 + 12 * index
    return imports


def branch_target(data: bytes, text: dict[str, int | str], address: int) -> int:
    displacement = address - int(text["addr"])
    require(displacement >= 0 and displacement + 4 <= int(text["size"]), "hook outside .text")
    word = struct.unpack_from("<I", data, int(text["offset"]) + displacement)[0]
    require(word & 0xFF000000 == 0xEB000000, f"expected unconditional ARM BL at {address:#x}")
    immediate = word & 0xFFFFFF
    if immediate & 0x800000:
        immediate -= 0x1000000
    return address + 8 + immediate * 4


def verify(profile_path: Path, binary_path: Path) -> None:
    profile = json.loads(profile_path.read_text(encoding="utf-8"))["wa"]
    binary = binary_path.read_bytes()
    require(hashlib.sha256(binary).hexdigest() == profile["sha256"], "SHA-256 mismatch")
    sections, by_name = elf_sections(binary)
    text = by_name[".text"]
    starts = function_starts(binary, by_name[".ARM.exidx"])
    imports = plt_imports(binary, sections, by_name)
    functions = {name: int(value, 16) for name, value in profile["functions"].items()}
    for name, address in functions.items():
        require(address in starts, f"{name} is not a recorded function start")
    for hook in profile["hooks"]:
        address = int(hook["at"], 16)
        require(hook["kind"] == "bl", f"unsupported hook kind at {address:#x}")
        name = hook["target"]
        expected = functions.get(name)
        if expected is None:
            expected = imports[profile["imports"][name]]
        actual = branch_target(binary, text, address)
        require(actual == expected, f"hook {address:#x} targets {actual:#x}, expected {expected:#x}")
    print("SHA-256: match")
    print("ELF: little-endian ARM32")
    print(f"Function starts: {len(functions)}/{len(functions)} match")
    print(f"BL hook targets: {len(profile['hooks'])}/{len(profile['hooks'])} match")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    try:
        verify(args.profile, args.binary)
    except (CheckError, KeyError, OSError, UnicodeError, ValueError, struct.error) as error:
        print(f"Verification failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
