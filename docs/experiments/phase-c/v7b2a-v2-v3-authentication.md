# Phase V7b-2a V2–V3 — Bluetooth MFi authentication succeeds

- **Historical vehicle run:** 5 December 2026, one approved probe boot
- **Starting point:** [V0–V1 inactive staging](v7b2a-v0-v1-staging.md)

With USB unplugged, the iPhone again established the Bluetooth iAP2 link, accepted identification, and requested an MFi certificate. The corrected probe waited for each radio confirmation. Its coprocessor read returned the 908-byte certificate; the resulting `0xAA01` packet went out in two transfers, **both accepted with status 0**. The iPhone acknowledged the certificate and sent a 20-byte challenge (`0xAA02`). The coprocessor produced a 128-byte signature, sent as `0xAA03`, and the iPhone acknowledged it. The iPhone then sent **`AuthenticationSucceeded` (`0xAA05`)**. The [redacted event record](../../../evidence/phase-c/v7b2a-v2-redacted.md) gives the message order.

The probe only acknowledged the subsequent messages. Their observed order was `0x4E0C`, `0x5702`, `0x4E0B`, `0x4E0A`, `0x4E0D`, `0x4E09`, and a second `0x5702`. No further iPhone message arrived during the following minute. This established the Bluetooth authentication path at the vehicle and showed a concrete Wi-Fi configuration request for V7c-1 to answer. It did not establish hotspot association or a CarPlay session.

The wireless adapter did not restart, and Bluetooth and hands-free operation remained available. After a full button restart, V3 showed the original adapter running, with no `armed` marker; the user confirmed hands-free and wired CarPlay worked normally. The first status request immediately after restart failed because the unit was still coming up; the second succeeded. The raw Bluetooth trace and iPhone sysdiagnose remained private.
