# Phase V7b-2 V2–V3 — certificate read succeeds; second radio transfer fails

- **Historical vehicle run:** 5 December 2026, one approved probe boot
- **Starting point:** [V0–V1 inactive staging](v7b2-v0-v1-staging.md)

With USB unplugged, the iPhone again accepted the Bluetooth iAP2 identification and requested an authentication certificate (`0xAA00`). The MFi coprocessor responded without an attached USB phone. The corrected `SENDRECV` preflight worked on its first attempt, with no I²C speed change. The probe read a 908-byte certificate in about 671 ms, and its private checksum matched the expected reference. This confirmed that the earlier `EIO` came from the register-read call form rather than a need for a USB session.

The probe split the resulting 928-byte iAP2 `0xAA01` packet into a 667-byte and a 261-byte radio transfer. The module accepted the first `0x6200` transfer with status **0** and rejected the immediately following transfer with status **7** (`illegal_state`). The probe stopped sending. The iPhone received no complete certificate and did not send a challenge (`0xAA02`) or an authentication result (`0xAA04`/`0xAA05`) during the observed minutes. This was a **probe send-sequencing failure**, not evidence that the iPhone rejected the certificate.

The wireless adapter stayed up; Bluetooth and hands-free operation remained available. After a full button restart, V3 showed the original adapter running again, no `armed` marker, and normal hands-free and wired CarPlay operation according to the user's check. V7b-2 remained only as an inactive file. A short power-button press before V2 had not restarted the head unit, so the one-boot marker persisted until the actual restart.

The next offline revision, V7b-2a, serializes radio chunks: it waits for the module's confirmation of one `0x6200` transfer before issuing the next. Raw vehicle and iPhone logs remained private.
