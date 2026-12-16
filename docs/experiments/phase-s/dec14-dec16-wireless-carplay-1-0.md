# Wireless CarPlay 1.0: integration and first Golf acceptance

**Prepared:** 14–16 December 2026. **Installed and first started:** 16 December 2026 on my Golf 7 Variant with P0254T. **Status:** hands-on checks confirmed the CarPlay functions and transitions with 1.0; longer everyday observation is the remaining acceptance step.

## What 1.0 brings together

The earlier R revisions solved different parts of the same session: [R3 recovered after an observed Wi-Fi loss](dec13-r2-r3-reconnection.md), [R5 improved discovery, control handling and USB coexistence](dec13-dec14-r5-usb-and-control.md), and [R4 closed a stale wireless session after a confirmed participant departure](dec14-r4-wifi-departure.md). Version 1.0 gives the radio, SAL and HMI starters one checked release profile. The existing CarPlay receiver still supplies the projection, display and media interfaces; the extension supplies the wireless transport, pairing, translation and session coordination.

The release profile has four independent selections, with the fast departure feature depending on reconnection:

| Selection | Purpose |
| --- | --- |
| Reconnection | R5 service discovery, bounded retry, control handling and USB guard. |
| Fast departure | R4 participant-list and data-silence decision before ending a stale wireless session. |
| Radio start recovery | One additional start opportunity after a specific positive intermediate check. |
| HMI readiness check | A bounded follow-up when the first startup check finds another required service still starting. |

The start profile is checked against the three expected starter files. The combined package also keeps the preceding state as a recovery path. The private installation archive, original firmware, proprietary QNX files and raw device captures are outside this research repository.

## Offline validation before installation

The host suite covered all twelve valid selection combinations in both startup orders, malformed or mixed references, interrupted preparation and rollback. ARM/QNX 6.5 guest tests exercised the startup decisions with simulated services, partial installation and restoration of the previous starter bytes. A separate verifier compared the expected package contents and phase-specific checksums. These checks established package consistency and startup behavior under the test conditions; they did not emulate a full iPhone-to-Golf session.

## A lockout found before 1.0 went live

Read-only inspection on 16 December found that the previous persistent version had stopped selecting its wireless components. Two unconfirmed starts had set a lockout: one short start was followed by about 31 minutes with the MIB off, and another start was followed by a restart within roughly a minute. A similar open-start marker had left the prior HMI path on its stock selection. These were observed state and timing facts; the cause of the repeated short MIB starts remained open.

Before the 1.0 installation, the old markers were reviewed and cleared in separately authorized recovery steps. The new release distinguishes an unfinished start after a long power-off from a quick repeated start and permits one recovery from a lockout carried over from an earlier start. The corresponding rules were tested on the host and in the QNX guest. Their rare failure paths have not been intentionally triggered on the vehicle with 1.0.

## Installation and vehicle acceptance on 16 December

The installation checked the known starting state and the package files before enabling the combined profile. After a normal restart, the read-only start evidence showed the selected radio and SAL services stable, the HMI and parallel-start checks confirmed, and the release report `CONFIRMED flags=1111 waited=0 credit=0`. The four selections were active. The `waited=0` and `credit=0` values mean that this successful start did not need the bounded HMI wait or the extra radio start opportunity.

I tested picture, sound, controls, Siri and phone use, Wi-Fi interruption/recovery, and switching between Wireless and USB CarPlay with 1.0 in the Golf. These hands-on function checks are separate from the machine-readable startup record, which verifies the selected components. The 1.0 milestone is a working integrated installation on this vehicle. Multi-day reliability and the behavior of the exceptional lockout paths remain for everyday observation.

This publication records the result and its evidence boundaries. It does not claim that 1.0 is a universal MST2 firmware update or a validated installation package for other units.
