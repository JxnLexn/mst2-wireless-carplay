# Phase V7b-1b V2b — USB access succeeds; later probe access still fails

- **Historical vehicle run:** 23 November 2026, same adapter boot as [V2a](v7b1b-v2a-speed-result.md)
- **Question:** does an intervening USB CarPlay session make the MFi device reachable to the Bluetooth probe?

The user connected the iPhone over USB until wired CarPlay started, then unplugged it and re-established the Bluetooth connection. During USB CarPlay, `mm-ipod` completed the authentication device sequence: it read the 908-byte certificate, received a 128-byte signature, and iOS reported `AuthenticationSucceeded` (`0xAA05`). This was an in-boot positive control for the device and the USB access path.

After USB removal, the Golf opened a new outbound SPP connection. Bluetooth iAP2 again reached `0xAA00`. The probe's **second** device test locked successfully, but its short register preflight returned `EIO` on 20 attempts. Setting 50 kHz returned success. The full first register step again returned `EIO` on 200 attempts over about 1.4 seconds. The probe unlocked and remained running. Roughly one minute separated USB removal and the second test.

The observation showed that a previous successful USB session did not make this probe sequence work later over Bluetooth. At the time, a USB-dependent power or reset state was a plausible explanation. It was **not established** by these two runs: the probe used a different device-control call form from the working USB driver. A later offline review revisited that distinction before another vehicle test.

The [redacted comparison](../../../evidence/phase-c/v7b1b-v2-redacted.md) records the V2a and V2b outcomes without raw I²C data, certificate material, device addresses, or private logs.
