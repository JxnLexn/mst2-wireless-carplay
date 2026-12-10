# Phase V7b-1 V2 — the first device transfer returns EIO

- **Historical vehicle run:** 23 November 2026, one approved probe boot
- **Starting point:** [V0–V1 inactive staging](v7b1-v0-v1-staging.md)
- **Result:** device open and lock worked; the first register transfer did not

With the iPhone connected over Bluetooth and USB unplugged, the probe again completed the iAP2 link and identification. The iPhone accepted `0x1D01` and requested the MFi certificate (`0xAA00`). The probe acknowledged the request and began its bounded local device test. The [redacted event record](../../../evidence/phase-c/v7b1-v2-redacted.md) preserves the sequence and limits without certificate or payload bytes.

`open("/dev/i2c99", O_RDWR)` succeeded. The driver lock returned success after 29 ms. The first step, sending register address `0x00`, then returned `EIO` on all 200 attempts over about 2.5 seconds. The probe stopped, unlocked successfully, and closed the device after about 2.63 seconds. It read no register and wrote no challenge. The adapter remained running. A read-only check tied `/dev/i2c99` to the expected I²C bridge process.

The iPhone diagnostic showed the same accepted identification and pending authentication state as V7a. A second Bluetooth session in the same boot repeated the link and certificate request, while the probe correctly skipped the already completed local test. The observed first Bluetooth connection lasted 86 seconds before the user disconnected it; no iAP2 authentication timeout was observed in that window.

As a control in the same boot, the user attached the iPhone over USB. `mm-ipod` accessed the device successfully, read a 908-byte certificate and a 128-byte signature, and iOS reported `AuthenticationSucceeded` (`0xAA05`). Wired CarPlay remained functional after the probe's failed access. At this stage the reason for the Bluetooth-side `EIO` was unresolved. The different bus speed and the device access form were candidates; the USB control ruled out a permanently broken chip.

The next historical probe, V7b-1b, was designed to separate the bus-speed and USB-state explanations. This V2 result did not establish that the chip required a USB iPhone.
