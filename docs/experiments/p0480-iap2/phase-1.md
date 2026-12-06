# P0480 iAP2 evaluation — Phase 1: USB compatibility

**Performed:** 19 November 2026, approximately 19:05–19:12 CET  
**Platform:** 2016 Golf 7 Variant, MIB2 Standard, `MST2_EU_VW_ZR_P0254T`  
**Result:** Passed across three USB sessions

Phase 1 evaluated the P0480 iAP2 driver on the P0254 test unit with the existing `iap2.cfg` configuration. The [Phase 0 reference](phase-0.md) established the original driver's USB behavior.

## Question

Would the newer driver load on this unit and preserve the observed wired CarPlay behavior across repeated iPhone connections?

## Method

The original driver and configuration were backed up and checked by SHA-256. The P0480 driver was copied into the existing driver location, read back, and checked by SHA-256; permissions and ownership were checked as well. The iPhone was connected and disconnected three times. Each run was checked through on-screen CarPlay behavior, the loaded `mm-ipod` module, PPS authentication state, and the decoded iAP2 log.

The original configuration remained in place throughout Phase 1.

## Observations

- The replacement driver was loaded in `mm-ipod` for all three connections. The process ended after each disconnection.
- The user reported normal CarPlay operation in all three runs. On-vehicle checks covered picture, sound, and Siri.
- Each log showed `IdentificationAccepted` and `AuthenticationSucceeded`; PPS reported an authenticated device.
- The iAP2 identification and device-message sequence changed consistently across the three runs:

| Observation | Phase 0: P0254 driver | Phase 1: P0480 driver |
| --- | --- | --- |
| USB transport | `USBHostTransportComponent` with iAP2 support | Same USB component, plus `TransportSupportsCarPlay` |
| Session acceptance | `IdentificationAccepted`, then successful authentication | Same outcome in each of three sessions |
| Additional device messages | Baseline message set | `4E0B` `DeviceTimeUpdate` and `4E0C` `DeviceUUIDNotification` appeared in each session |

Phone calls, navigation, a cold boot with this driver, and longer-term behavior remained separate checks for later stages.

## Evidence

The [selected, redacted iAP2 excerpt](../../../evidence/p0480-iap2/phase-1-redacted.log) preserves the relevant event order from all three USB sessions. The full captures, OEM driver files, configuration, and device-specific values remain in private research storage.

## Tools

The historical run used a private `mib_phase1.py` runner for backup, installation, checks, and rollback. The public [capture and analysis tools](../../../tools/README.md) support comparison of decoded logs captured from a compatible unit. They were created after the vehicle run.

## Outcome and handoff

The newer driver passed this bounded wired-CarPlay compatibility check. At the end of Phase 1, the P0480 driver remained installed with the original `iap2.cfg`. Phase 2 then tested a Wi-Fi configuration using the same driver.
