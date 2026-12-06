# Phase C2 v2 — keep SPP connected through the USB CarPlay handoff

- **Performed:** 19 November 2026, one approved vehicle run
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T
- **Result:** the vehicle kept the iPhone's SPP link open during and after wired CarPlay; the iPhone sent no observed SPP payload

[C2 v1](c2-v1-bluetooth-probe.md) found that the iPhone opened SPP when wired CarPlay began, then the vehicle disconnected SPP with the other phone profiles about two seconds later. The v2 probe tested whether that local disconnect was the reason no iAP2 reply had been observed. The run used the existing one-boot selection gate after separate user approval. The subsequent restart selected the original wireless adapter.

## Change to the probe

Static analysis identified the sole call to `DeviceManager::DisconnectDevice` used for the vehicle's mixed profile disconnect. The v2 extension added a third hook at `0x15db50`. While its SPP state was connected, it removed the SPP bit from a **mixed** disconnect mask before forwarding the call to the original function. A request to disconnect SPP alone passed through unchanged. It also registered a handler for module response `0x6301` so its value could be recorded.

The public [C2 v2 profile](../../../tools/profiles/p0254t-wa-c2v2.json) and [`probe-v2` build option](../../../tools/wcp-bt/build.py) reproduce this behavior offline from a user-supplied executable. The public source reconstructs the historical behavior from a retained later prototype. The public output binary is not the historical binary used in this vehicle run. No patched original executable is distributed here.

## Vehicle observation

The module again accepted the SPP service-UUID request `0x6205` with status `0`. As the wired CarPlay state moved from `Idle` to `Connecting`, the iPhone requested SPP. The vehicle authorized it and the probe sent the six-byte iAP2 detection sequence. The module returned `0x6301` with value `0`, consistent with a successful local send; this response alone did not prove that the iPhone processed the bytes.

About two seconds later the vehicle requested its normal mixed disconnect. The hook changed the mask from `0x23` to `0x22`: hands-free and phonebook services disconnected while SPP remained (`connected_services=0x1`). Wired CarPlay continued normally during the approximately five-minute observation. After USB was unplugged, SPP remained connected, the usual phone profiles reconnected, and no new local SPP disconnect was observed. The module logged warnings during the phonebook transition; no functional effect was observed in this run.

The probe recorded no incoming SPP payload during the USB session or after unplugging. In the USB iAP2 connection updates, the phone reported profile ID `13` after SPP connected. Its meaning was unknown; the P0254 driver labels ID `7` as `iAP2Link`. The iPhone did not join the vehicle hotspot in this observation. The [redacted event extract](../../../evidence/phase-c/c2-v2-redacted.md) records the sequence without raw identifiers or phone data.

## What this established

The v2 run showed that this P0254 unit can keep SPP connected through the USB CarPlay handoff while wired CarPlay and the observed phone functions continue. Extending link lifetime did not produce an iAP2 response from the iPhone. The next investigation therefore focused on the first bytes sent over SPP and on verifying the probe's data path with another peer. These later questions belong to subsequent phases.

The public offline reproduction builds three-hook `probe-v2` and two-hook `restore` copies from the exact P0254 input. The structural verifier checks that the original file changes only in the reused program header and the three expected hook words for `probe-v2`. The [offline verification record](../../../evidence/phase-c/c2-v2-offline-verification.md) gives the checks and build hashes. These offline checks are separate from the historical vehicle result.
