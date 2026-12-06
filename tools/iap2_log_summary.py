#!/usr/bin/env python3
"""Print selected iAP2 events from decoded logs without printing payload values."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


EVENTS = {
    "1D00": "StartIdentification",
    "1D01": "IdentificationInformation",
    "1D02": "IdentificationAccepted",
    "AA00": "RequestAuthenticationCertificate",
    "AA01": "AuthenticationCertificate",
    "AA02": "RequestAuthenticationChallenge",
    "AA03": "AuthenticationResponse",
    "AA05": "AuthenticationSucceeded",
    "4E01": "BluetoothComponentInformation",
    "4E03": "StartBluetoothConnectionUpdates",
    "4E04": "BluetoothConnectionUpdate",
    "4E0B": "DeviceTimeUpdate",
    "4E0C": "DeviceUUIDNotification",
    "4E0D": "DeviceWirelessCarPlayStatus",
    "5702": "RequestAccessoryWiFiConfigurationInformation",
    "5703": "AccessoryWiFiConfigurationInformation",
}

EVENT_RE = re.compile(r"\[([0-9A-Fa-f]{4})\]\s*([A-Za-z][A-Za-z0-9]*)")
FIELD_RE = re.compile(
    r"\]\s*(USBHostTransportComponent|BluetoothTransportComponent|WiFiTransportComponent|"
    r"TransportSupportsCarPlay)\s*:?\s*$"
)
BT_MAC_RE = re.compile(r"\]\s*BluetoothTransportMediaAccessControlAddress\s*:")
SSID_RE = re.compile(r"\]\s*WiFi SSID\s*:")
PASSPHRASE_RE = re.compile(r"\]\s*Passphrase\s*:")
STATUS_RE = re.compile(r"\]\s*DeviceWirelessCarPlayStatus:\s*([0-9A-Fa-f]{2})\s*$")


def summarize(decoded_log: str) -> list[str]:
    """Return only fixed labels, redaction markers, and a bounded status code."""
    result: list[str] = []
    for line in decoded_log.splitlines():
        if line.strip() in {"WiFi connection enabled", "Bluetooth connection enabled"}:
            result.append(line.strip())
            continue

        event = EVENT_RE.search(line)
        if event:
            code = event.group(1).upper()
            label = EVENTS.get(code)
            if label == event.group(2):
                result.append(f"{code} {label}")
                continue

        field = FIELD_RE.search(line)
        if field:
            result.append(field.group(1))
            continue

        if BT_MAC_RE.search(line):
            result.append("BluetoothTransportMediaAccessControlAddress: [REDACTED]")
            continue
        if SSID_RE.search(line):
            result.append("WiFi SSID: [REDACTED]")
            continue
        if PASSPHRASE_RE.search(line):
            result.append("Passphrase: [REDACTED]")
            continue

        status = STATUS_RE.search(line)
        if status:
            code = status.group(1).upper()
            if code in {"00", "01", "02", "03"}:
                result.append(f"DeviceWirelessCarPlayStatus: 0x{code}")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path, help="locally captured decoded iAP2 logs")
    args = parser.parse_args()
    for number, path in enumerate(args.logs, start=1):
        if number > 1:
            print()
        print(f"# Session {number}")
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            parser.error(f"Cannot read session {number}: {error.strerror}")
        print("\n".join(summarize(content)) or "(no selected events)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
