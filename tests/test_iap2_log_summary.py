"""Privacy and event-selection checks for the public iAP2 log reader."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from iap2_log_summary import summarize  # noqa: E402


class SummaryTests(unittest.TestCase):
    def test_selects_phase_2b_bluetooth_events_without_address(self):
        log = """Bluetooth connection enabled
    (n= 370)[1D01] IdentificationInformation:
        (n=  34)[   17] BluetoothTransportComponent:
            (n=  17)[    1] BluetoothTransportMediaAccessControlAddress: aa:bb:cc:dd:ee:ff
    (n=  21)[4E01] BluetoothComponentInformation:
    (n=  12)[4E03] StartBluetoothConnectionUpdates:
    (n=  11)[4E04] BluetoothConnectionUpdate:
    (n=  11)[4E04] BluetoothConnectionUpdate:
"""
        result = summarize(log)
        self.assertEqual(
            result,
            [
                "Bluetooth connection enabled",
                "1D01 IdentificationInformation",
                "BluetoothTransportComponent",
                "BluetoothTransportMediaAccessControlAddress: [REDACTED]",
                "4E01 BluetoothComponentInformation",
                "4E03 StartBluetoothConnectionUpdates",
                "4E04 BluetoothConnectionUpdate",
                "4E04 BluetoothConnectionUpdate",
            ],
        )
        self.assertNotIn("aa:bb:cc:dd:ee:ff", "\n".join(result))

    def test_selects_phase_2_events_in_order(self):
        log = """WiFi connection enabled
    (n= 328)[1D01] IdentificationInformation:
        (n=  23)[   24] WiFiTransportComponent:
            (n=   4)[    4] TransportSupportsCarPlay
    (n=   6)[1D02] IdentificationAccepted
    (n=   6)[AA05] AuthenticationSucceeded
    (n=   6)[5702] RequestAccessoryWiFiConfigurationInformation
    (n=  55)[5703] AccessoryWiFiConfigurationInformation:
        (n=  15)[    1] WiFi SSID: private-network
        (n=  24)[    2] Passphrase: private-password
    (n=  11)[4E0D] DeviceWirelessCarPlayStatus:
        (n=   5)[    0] DeviceWirelessCarPlayStatus: 01
"""
        result = summarize(log)
        self.assertEqual(
            result,
            [
                "WiFi connection enabled",
                "1D01 IdentificationInformation",
                "WiFiTransportComponent",
                "TransportSupportsCarPlay",
                "1D02 IdentificationAccepted",
                "AA05 AuthenticationSucceeded",
                "5702 RequestAccessoryWiFiConfigurationInformation",
                "5703 AccessoryWiFiConfigurationInformation",
                "WiFi SSID: [REDACTED]",
                "Passphrase: [REDACTED]",
                "4E0D DeviceWirelessCarPlayStatus",
                "DeviceWirelessCarPlayStatus: 0x01",
            ],
        )
        self.assertNotIn("private-network", "\n".join(result))
        self.assertNotIn("private-password", "\n".join(result))

    def test_drops_certificate_challenge_uuid_and_unknown_payload(self):
        log = """    (n= 918)[AA01] AuthenticationCertificate:
        (n= 912)[    0] AuthenticationCertificate: SECRET-CERTIFICATE-BYTES
    (n=  30)[AA02] RequestAuthenticationChallenge:
        (n=  24)[    0] AuthenticationChallenge: SECRET-CHALLENGE-BYTES
    (n=  47)[4E0C] DeviceUUIDNotification:
        (n=  41)[    0] DeviceUUID: SECRET-UUID
    (n=   6)[1D02] IdentificationAccepted EXTRA-SECRET
"""
        output = "\n".join(summarize(log))
        self.assertIn("AA01 AuthenticationCertificate", output)
        self.assertIn("AA02 RequestAuthenticationChallenge", output)
        self.assertIn("4E0C DeviceUUIDNotification", output)
        for secret in ("SECRET-CERTIFICATE", "SECRET-CHALLENGE", "SECRET-UUID", "EXTRA-SECRET"):
            self.assertNotIn(secret, output)


if __name__ == "__main__":
    unittest.main()
