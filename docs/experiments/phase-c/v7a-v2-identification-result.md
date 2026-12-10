# Phase V7a V2 — iOS accepts Bluetooth identification

- **Historical vehicle run:** 23 November 2026, one approved probe boot
- **Starting point:** [V0–V1 inactive staging](v7a-v0-v1-staging.md)
- **Result:** `IdentificationAccepted` (`0x1D02`) followed by `RequestAuthenticationCertificate` (`0xAA00`)

The iPhone was connected to the Golf over Bluetooth without a USB cable. The V7a probe used the existing outbound SPP path and established an iAP2 link. The [redacted event record](../../../evidence/phase-c/v7a-v2-redacted.md) aligns the head-unit log, iPhone `accessoryd` report, and a private HCI capture.

The probe read the installed configuration successfully and built a 214-byte identification control message. It sent the resulting 224-byte iAP2 packet in one HIF `0x6200` transfer. The module reported status 0. The iPhone acknowledged the packet and sent `0x1D02`; then it sent `0xAA00`. The probe acknowledged these messages and sent no certificate, as designed.

On the iPhone, `accessoryd` reported a connected Bluetooth iAP2 link, an accepted identification state, and the start of accessory authentication. It identified Device Notifications, Wi-Fi Info Sharing, and Bluetooth Connection Status. CarPlay was absent from the reported three features. That observation does not establish whether CarPlay would appear after successful authentication.

This result answers the V7a question: iOS accepted the Bluetooth transport assignment in this packet and moved to the MFi authentication step. V7a did not complete authentication or start a Wireless CarPlay session. The following V7b work required a separately reviewed path to the unit's authentication coprocessor and a fresh challenge response. During this V2 boot, hands-free, audio, and phonebook behavior were not individually checked.
