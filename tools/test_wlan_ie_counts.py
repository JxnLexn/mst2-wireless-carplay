#!/usr/bin/env python3
"""Synthetic pcap and pcapng checks for the aggregate IE counter."""

import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import wlan_ie_counts as w

TARGET = bytes.fromhex("021122334455")
OTHER = bytes.fromhex("0266778899aa")


def frame(subtype, bssid, apple):
    radiotap = b"\x00\x00\x08\x00\x00\x00\x00\x00"
    header = bytes([subtype << 4, 0]) + bytes(8) + bssid + bssid + bytes(2)
    fixed = bytes(12)
    ssid = b"\x00\x07Private"
    ie = b"\xdd\x45" + w.APPLE + bytes(65) if apple else b""
    return radiotap + header + fixed + ssid + ie


def pcap(frames):
    header = struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 127)
    return header + b"".join(struct.pack("<IIII", 0, 0, len(f), len(f)) + f for f in frames)


def block(kind, payload):
    size = 12 + len(payload)
    return struct.pack("<II", kind, size) + payload + struct.pack("<I", size)


def pcapng(frames):
    section = block(0x0A0D0D0A, struct.pack("<IHHq", 0x1A2B3C4D, 1, 0, -1))
    interface = block(1, struct.pack("<HHI", 127, 0, 65535))
    enhanced = b"".join(block(6, struct.pack("<IIIII", 0, 0, 0, len(f), len(f)) +
                              f + bytes((-len(f)) % 4)) for f in frames)
    return section + interface + enhanced


def main():
    frames = [frame(8, TARGET, True), frame(8, TARGET, True),
              frame(5, TARGET, False), frame(5, TARGET, True), frame(8, OTHER, True)]
    expected = {5: [2, 1, 1], 8: [2, 2, 2]}
    assert w.count(pcap(frames), TARGET) == expected
    assert w.count(pcapng(frames), TARGET) == expected
    with tempfile.TemporaryDirectory(prefix="wcp-ie-test-") as temp_dir:
        capture = Path(temp_dir) / "capture.pcap"
        capture.write_bytes(pcap(frames))
        run = subprocess.run([sys.executable, str(Path(w.__file__)), str(capture),
                              "--bssid", ":".join(f"{byte:02x}" for byte in TARGET)],
                             capture_output=True, text=True, check=True)
        assert "beacons: 2; Apple 00:a0:40 type 0: 2; IE last: 2" in run.stdout
        assert "probe responses: 2; Apple 00:a0:40 type 0: 1; IE last: 1" in run.stdout
        assert "Private" not in run.stdout and "02:11:22:33:44:55" not in run.stdout
    print("IE aggregate parser: pcap, pcapng, target filtering, and output redaction passed")


if __name__ == "__main__":
    main()
