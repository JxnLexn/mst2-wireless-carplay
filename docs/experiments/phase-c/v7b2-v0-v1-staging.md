# Phase V7b-2 V0–V1 — stage Bluetooth authentication

- **Historical vehicle preparation:** 5 December 2026
- **Starting point:** [V7b-2 offline probe](v7b2-offline-preparation.md)

The read-only V0 check found the original wireless adapter running from its original path and no `armed` marker. The inactive file was still the prior V7b-1b build. V7b-1c had been built offline but had never run on the vehicle.

After separate V1 approval, the historical runner uploaded V7b-2, verified its SHA-256 before and after the rename, and left it inactive. The staged file was 1,107,403 bytes with a hash beginning `ddfe7a8f`. A subsequent status check still showed the original adapter running, with no `armed` marker. Bluetooth authentication over the new probe had not yet been attempted on the vehicle.

The [public source and synthetic tests](../../../tools/README.md#phase-v7b-2-bluetooth-authentication-responses) reproduce the intended probe logic. They do not include the historical patched executable or the vehicle configuration.
