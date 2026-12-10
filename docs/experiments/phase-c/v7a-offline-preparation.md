# Phase V7a — prepare Bluetooth iAP2 identification

- **Historical preparation:** 23 November 2026
- **Status at this point:** offline build and checks complete; vehicle stages pending
- **Previous step:** [V7 plan](v7-identification-plan.md)

## Identification message

The probe constructs `IdentificationInformation` (`0x1D01`) from selected fields in the installed `/tsd/etc/sal/carplay/iap2.cfg`. It reads accessory identity and language fields, the Bluetooth component's ID, name and address, and the Wi-Fi component's ID, name and CarPlay flag. It excludes the USB transport, external accessory protocol, and location components. SSID and passphrase are not included in the message or logs. A missing configuration, an overlong field, or an invalid Bluetooth address prevents transmission of `0x1D01`.

The active Bluetooth component carries `TransportSupportsiAP2Connection`; the Wi-Fi component carries `TransportSupportsCarPlay` when configured. The former assignment was inferred from the USB identification structure and was the central question for the vehicle test. The synthetic fixture produces a 210-byte control message; the installed configuration later produced 214 bytes. These lengths are observations from different inputs, not interchangeable hashes of one binary.

## Link handling and limits

V7a extends the V6 Bluetooth iAP2 link with length and checksum validation, reassembly of split `0x6300` receives, PSN/PAN tracking, acknowledgements, bounded retries, and `0x6301`/`0x6302` send and flow handling. It transmits after the stock receive callback returns. The probe allows at most 40 HIF sends, three attempts per data packet, two identification responses, and a 1,024-byte receive buffer. It logs message IDs, lengths, and counters. On `RequestAuthenticationCertificate` (`0xAA00`), it sends an ACK and stops at the authentication boundary.

The [source and reproduction commands](../../../tools/README.md#phase-v7a-bluetooth-iap2-identification) use a separate V7a profile and four reviewed hooks. The public source is a reconstruction from the retained prototype. Its generated executable has a different hash from the historical vehicle artifact and belongs in a private build directory. The configuration is read from the unit at runtime; this repository contains synthetic fixtures only.

## Offline evidence

The independent host test decoded the generated `0x1D01` parameters and exercised 120 checks, including duplicate or split packets, invalid checksums and lengths, lost ACKs, flow stop, send failure, and disconnect during transmission. The local reconstruction passed 120/120. The offline structural verifier confirmed one reused program header, the preserved QNX note, four selected hooks, and unchanged original bytes outside the header and hooks. See the [verification record](../../../evidence/phase-c/v7a-offline-verification.md).

Before V2, the installed configuration, inactive staging state, and one-boot selection path were to be checked separately. No offline test could establish whether iOS would accept the Bluetooth transport assignment.
