# Phase V7b-1b V2a — 50 kHz does not clear EIO

- **Historical vehicle run:** 23 November 2026, first comparison in one approved probe boot
- **Starting point:** [V0–V1 inactive staging](v7b1b-v0-v1-staging.md)

With USB unplugged, the iPhone and Golf repeated the established Bluetooth iAP2 path through accepted identification (`0x1D02`) and the certificate request (`0xAA00`). The probe's first local device test acquired the lock after 24 ms. Its short register-`0x00` preflight returned `EIO` on 20 attempts over 773 ms.

The probe then set the I²C bus speed to **50,000 Hz**; the bridge reported success. The full register-`0x00` step still returned `EIO`. It stopped after 186 attempts when the time budget was reached, unlocked successfully, and left the wireless adapter running. The total lock interval was about 3.85 seconds, longer than the initial estimate because the preflight attempts were slower than expected. `mm-ipod` was not running during this Bluetooth-only portion.

This ruled out the 40-versus-50 kHz difference as the sole explanation for the failed transfer. It left the access form and device state unresolved. The next comparison reused the same boot after a successful USB CarPlay session. No certificate or signature was sent over Bluetooth in V2a.
