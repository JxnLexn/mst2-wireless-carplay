# Phase O0 — plan a volatile Apple IE comparison

- **Recorded:** 20 November 2026, after [D3](../phase-d/d2-d3-read-result.md)
- **Type:** offline test-plan draft
- **Vehicle action at this stage:** none

[D2](../phase-d/d2-d3-read-result.md) confirmed five bounded `adf0` reads from the UGZZF module. A working reference adapter's beacons carried an Apple Device Information Element with OUI `00:a0:40`, while the Golf's captured beacons did not. The [Pi comparison](../phase-d/bridge-from-w.md) verified IE transmission but did not measure an iPhone response to both variants.

## Experimental question

Would the iPhone show signs of a wireless CarPlay start when the Golf's own beacon and probe response carry the Apple IE? The proposed comparison keeps the Golf's SSID, BSSID, network credentials, Bluetooth pairing, and CarPlay receiver in place. A change in the iPhone's behavior between a stock boot and an IE boot would be evidence about this IE on that platform.

The observable signals were mDNS discovery for `_airplay._tcp`, a CarPlay Control API advertisement, TCP connections to the MIB receiver, and Bluetooth state changes. Wi-Fi association alone was insufficient because a saved network can join automatically. A run with no CarPlay start would leave the missing Bluetooth iAP2 and session-control paths unresolved.

## Proposed mechanism and gates

The module builds AP frames internally. The host's documented AP-start message has no custom-IE field. The initial hypothesis was a temporary change to module RAM, restored by a module reset. Before designing such a change, the plan required four offline answers:

1. **O1:** locate the beacon and probe-response construction path and establish buffer ownership and length.
2. **O2:** identify a single-word entry point that can be redirected without a partly written instruction.
3. **O3:** identify a RAM candidate outside known code, data, stacks, and pools.
4. **O4:** establish the cache and uncached-address rules for that RAM.

The next proposed vehicle stage, **E0**, was read-only: compare the relevant code and table windows with the image and observe the RAM candidate over time. Later write and execution stages required their own plans and approvals. At O0, O1–O4 were still open and no Apple IE had been inserted into the Golf's frames.

The historical plan was an investigation of this specific `X101A_D408` module image. Its firmware bytes, complete captures, Bluetooth address, and constructed device-specific IE remain in private research storage.
