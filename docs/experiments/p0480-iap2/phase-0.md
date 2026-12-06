# P0480 iAP2 evaluation — Phase 0: read-only baseline

**Performed:** 19 November 2026, approximately 18:59–19:02 CET  
**Platform:** 2016 Golf 7 Variant, MIB2 Standard, `MST2_EU_VW_ZR_P0254T`  
**Result:** Passed

This was Phase 0 of the P0480 iAP2 driver evaluation. It preceded the later A–F development plan. The purpose was to establish a reference for the installed P0254 driver and a normal wired CarPlay session before the Phase 1 driver comparison.

## Question

Could the installed iAP2 driver and configuration be verified, and how did the original USB session behave when the iPhone connected and disconnected?

## Method

The test read the installed driver and configuration, compared their size and SHA-256 values with privately retained originals, and checked the `mm-ipod` process before, during, and after a wired CarPlay session. It also checked filesystem state and captured the driver's decoded iAP2 log. Phase 0 made read-only checks on the head unit.

## Observations

- The installed iAP2 driver and `iap2.cfg` matched the expected P0254 originals.
- The root filesystem reported mount flags `0x0`; `/tsd/var` had approximately 3.4 GB free. These values established the storage preconditions for the next test stage.
- `mm-ipod` started with the connected iPhone and ended after disconnection. The driver was loaded for each USB connection.
- The recorded `IdentificationInformation` included a `USBHostTransportComponent` with iAP2 support and a CarPlay interface number. The iPhone then sent `IdentificationAccepted`; the authentication exchange ended with `AuthenticationSucceeded`.
- The driver's decoded RAM log supplied a usable observation channel for later comparison runs.

## Evidence

The [selected, redacted iAP2 excerpt](../../../evidence/p0480-iap2/phase-0-redacted.log) preserves the event order and transport labels. The complete capture, original firmware files, and device-specific values remain in private research storage.

## Tools

The historical read-only run used a private runner named `mib_phase0.py`. The public [capture and analysis tools](../../../tools/README.md) support the decoded-log portion of this experiment on a compatible unit. They were created after the original vehicle run.

## Outcome

All Phase 0 checks passed. The verified P0254 USB session became the reference for the subsequent P0480 driver test in Phase 1.
