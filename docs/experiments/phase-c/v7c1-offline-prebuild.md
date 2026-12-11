# Phase V7c-1 — prepare the post-authentication Wi-Fi handoff

- **Historical preparation:** 4 December 2026
- **Starting point:** [V7c handoff plan](v7c-handoff-plan.md) and [V7b-2 offline probe](v7b2-offline-preparation.md)
- **Status at this point:** built and checked offline, before the V7b-2 vehicle run

This variant was prepared in advance. Whether the Bluetooth radio would accept the two transfers of a full authentication certificate remained unknown. The V7c-1 vehicle test depended on that result.

V7c-1 preserves V7b-2's certificate and challenge exchange. After the iPhone reports `AuthenticationSucceeded` (`0xAA05`), it sends `0x4E01` and `0x4E03` for the Bluetooth transport. Its identification advertises the Wi-Fi transport with iAP2 and CarPlay flags. It accepts `0x4E0E`, answers `0x5702` or `0x4E0E` with `0x5703`, and records `0x4E0D` plus any `0x4300` or `0x4301` message IDs. The probe reads the installed Wi-Fi configuration at runtime. It limits `0x5703` to three responses per session and total sends to 80. The log records message IDs, lengths, and outcomes rather than the SSID or passphrase.

The historical host fixture passed **183/183** checks. The [public reconstruction](../../../tools/README.md#phase-v7c-1-offline-wi-fi-handoff-prebuild) passes the same count with synthetic network and coprocessor data. A private P0254T build passes the structural verifier: one reused program header, four reviewed hooks, and unchanged original bytes elsewhere. The built executable stays outside this repository. No V7c-1 copy had been staged on or run in the vehicle at this point.
