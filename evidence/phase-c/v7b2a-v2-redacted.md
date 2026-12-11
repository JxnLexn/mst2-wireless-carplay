# V7b-2a V2 redacted event record

This is a paraphrased sequence from the private 5 December 2026 vehicle log. It preserves message order, lengths, and result codes. It omits Bluetooth addresses, configuration values, packet payloads, the MFi certificate, the challenge and signature, and private checksums.

| Step | Head unit and radio observation | iPhone response |
| --- | --- | --- |
| 1 | Outbound SPP connection; iAP2 detection and link handshake | Link established |
| 2 | Sent 224-byte identification packet (`0x1D01`) after `0x1D00`; each radio transfer confirmed with status 0 | `IdentificationAccepted` (`0x1D02`), then `RequestAuthenticationCertificate` (`0xAA00`) |
| 3 | Coprocessor preflight succeeded on first attempt; 908-byte certificate read without USB; sent `0xAA01` in two separately confirmed radio transfers, both status 0 | Acknowledged certificate and sent 20-byte challenge (`0xAA02`) |
| 4 | Coprocessor returned 128-byte signature; sent `0xAA03` and received radio status 0 | Acknowledged signature and sent `AuthenticationSucceeded` (`0xAA05`) |
| 5 | Acknowledged the remaining incoming messages, without sending Wi-Fi configuration | Sent `0x4E0C`, `0x5702`, `0x4E0B`, `0x4E0A`, `0x4E0D`, `0x4E09`, and a second `0x5702` |

No additional incoming message was recorded during the next observed minute. The probe did not answer either `0x5702`, so this run established Bluetooth MFi authentication and the next request, rather than a WLAN join or CarPlay session.
