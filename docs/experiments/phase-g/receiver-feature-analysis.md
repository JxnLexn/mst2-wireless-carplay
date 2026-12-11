# Receiver feature bits and hook feasibility

- **Historical offline analysis:** 5 December 2026
- **Starting point:** [V7c-1 `Unsupported` rejection](../phase-c/v7c1-ios-sysdiagnose.md)
- **Scope:** P0254T CarPlay receiver and SAL binaries; no vehicle change

Static analysis traced `AirPlayGetFeatures` through the receiver property callback. The receiver combines a fixed feature constant with any delegated `features` property. The SAL delegate ignores that property, yielding the measured TXT value `features=0x444C0B80,0x1`. The same feature calculation also reaches `/info`. The stock Bonjour TXT construction supplies `deviceid`, `features`, `flags`, `fv`, `model`, and `srcvers`; it supplies no `pi` or `pk` fields.

The inspected CarPlay libraries and SAL had `/auth-setup` but no `/pair-setup` or `/pair-verify` implementation and no SRP, Ed25519, X25519, or ChaCha pairing code. Thus a changed feature advertisement alone would be diagnostic: an iPhone proceeding to `/pair-setup` would still need an implementation of that endpoint and encrypted control channel.

The candidate receiver functions were exported and called through their PLT entries. Neither the receiver nor support library used `DT_SYMBOLIC`, and SAL loaded the CarPlay libraries at startup. This made a preload library a plausible way to override feature calculation and add TXT fields while leaving original files intact. At this stage the QNX loader behavior and a compatible ARM `.so` build had not yet been tested on the unit.
