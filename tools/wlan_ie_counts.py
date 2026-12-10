#!/usr/bin/env python3
"""Count Apple vendor IEs in one BSSID's beacon and probe-response frames.

Reads a private radiotap pcap/pcapng capture. Prints aggregate counts only;
never prints SSIDs, addresses, payloads, or filenames. It does not write files.
"""

import argparse
import re
import struct
from pathlib import Path

APPLE = b"\x00\xa0\x40\x00"


def packets(raw):
    magic = raw[:4]
    if magic in (b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4"):
        endian = "<" if magic == b"\xd4\xc3\xb2\xa1" else ">"
        if len(raw) < 24 or struct.unpack_from(endian + "I", raw, 20)[0] != 127:
            raise ValueError("capture must use radiotap linktype 127")
        offset = 24
        while offset + 16 <= len(raw):
            incl = struct.unpack_from(endian + "I", raw, offset + 8)[0]
            if offset + 16 + incl > len(raw):
                break
            yield raw[offset + 16:offset + 16 + incl]
            offset += 16 + incl
    elif magic == b"\x0a\x0d\x0d\x0a":
        offset, endian, links = 0, "<", []
        while offset + 12 <= len(raw):
            if raw[offset:offset + 4] == magic:
                endian = "<" if raw[offset + 8:offset + 12] == b"\x4d\x3c\x2b\x1a" else ">"
                links = []
            kind, length = struct.unpack_from(endian + "II", raw, offset)
            if length < 12 or offset + length > len(raw) or \
                    struct.unpack_from(endian + "I", raw, offset + length - 4)[0] != length:
                break
            if kind == 1 and length >= 20:
                links.append(struct.unpack_from(endian + "H", raw, offset + 8)[0])
            elif kind == 6 and length >= 32:
                interface, _, _, cap = struct.unpack_from(endian + "IIII", raw, offset + 8)
                if interface < len(links) and links[interface] == 127 and 28 + cap <= length - 4:
                    yield raw[offset + 28:offset + 28 + cap]
            offset += length
    else:
        raise ValueError("capture must be pcap or pcapng")


def management(packet):
    if len(packet) < 8:
        return None
    header = struct.unpack_from("<H", packet, 2)[0]
    if header < 8 or header + 36 > len(packet):
        return None
    present = struct.unpack_from("<I", packet, 4)[0]
    field_offset, word = 8, present
    while word & 0x80000000 and field_offset + 4 <= header:
        word = struct.unpack_from("<I", packet, field_offset)[0]
        field_offset += 4
    if present & 1:
        field_offset = (field_offset + 7) & ~7
        field_offset += 8
    flags = packet[field_offset] if present & 2 and field_offset < header else 0
    frame = packet[header:]
    if flags & 0x10 and len(frame) >= 4:
        frame = frame[:-4]
    control = frame[0]
    subtype = (control >> 4) & 15
    if control & 0x0c or subtype not in (5, 8):
        return None
    ies, pos = [], 36
    while pos + 2 <= len(frame):
        kind, length = frame[pos:pos + 2]
        if pos + 2 + length > len(frame):
            break
        ies.append((kind, frame[pos + 2:pos + 2 + length]))
        pos += 2 + length
    return subtype, frame[16:22], ies


def count(raw, bssid):
    result = {5: [0, 0, 0], 8: [0, 0, 0]}
    for packet in packets(raw):
        parsed = management(packet)
        if parsed is None or parsed[1] != bssid:
            continue
        subtype, _, ies = parsed
        total, apple, last = result[subtype]
        matched = [index for index, (kind, body) in enumerate(ies)
                   if kind == 221 and len(body) == 69 and body.startswith(APPLE)]
        result[subtype] = [total + 1, apple + bool(matched),
                           last + bool(matched and matched[-1] == len(ies) - 1)]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--bssid", required=True, help="target BSSID; never printed")
    args = parser.parse_args()
    if not re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", args.bssid):
        parser.error("--bssid needs six colon-separated hexadecimal bytes")
    try:
        result = count(args.capture.read_bytes(), bytes.fromhex(args.bssid.replace(":", "")))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Capture analysis failed: {error}\n")
    if not any(result[subtype][0] for subtype in (5, 8)):
        parser.exit(1, "No beacon or probe-response frames for the target BSSID\n")
    for subtype, name in ((8, "beacons"), (5, "probe responses")):
        total, apple, last = result[subtype]
        print(f"{name}: {total}; Apple 00:a0:40 type 0: {apple}; IE last: {last}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
