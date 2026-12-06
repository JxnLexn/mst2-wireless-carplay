# Phase C2 v3 — retry iAP2 startup over SPP

- **Performed:** 19 November 2026, one approved vehicle run
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T
- **Result:** the module confirmed 20 outbound probe packets while the iPhone's SPP link stayed connected; no inbound SPP payload was observed

[C2 v2](c2-v2-preserve-spp.md) kept SPP connected through the USB CarPlay handoff, but the iPhone sent no observed reply to the six-byte iAP2 detection sequence. C2 v3 tested two possible startup omissions: a repeated detection sequence and the link SYN used by the head unit's own USB iAP2 driver.

## Probe design

The v3 probe retained the v2 SPP disconnect hook and added a bounded send sequence. On SPP connection it sent the six-byte detection sequence. If no SPP payload arrived, it alternated that sequence with the fixed 29-byte link SYN from the earlier USB session. It stopped after 20 packets or after receiving SPP data. The intended gap between packets was at least 700 ms, measured with the P0254 `ftime` import. The send check ran only when another HIF message arrived from the module; it was not an independent timer.

The probe also recorded the first 300 HIF messages after SPP connection. For most opcodes it logged only the opcode and length. For `0x6xxx` it recorded up to 48 payload bytes in the private device log. The public [source](../../../tools/wcp-bt/wcp_bt.c) reconstructs the historical v3 behavior as a separate `probe-v3` build option, using the [v3 profile](../../../tools/profiles/p0254t-wa-c2v3.json). It does not contain a device address, credential, or captured private payload. Raw probe logs and patched OEM binaries remain outside this repository.

## Vehicle observation

The module accepted the service-UUID request `0x6205`. The iPhone opened SPP as wired CarPlay moved to `Connecting`, and the v2 hook again preserved SPP by changing the vehicle's mixed disconnect mask from `0x23` to `0x22`. SPP stayed connected through the USB session and after unplugging. Wired CarPlay operated during the run, and the normal phone services reconnected after unplugging.

The probe sent all 20 packets: ten detections of six bytes and ten link SYNs of 29 bytes. The module confirmed each send with `0x6200` status `0` and `0x6301` value `0`. The first four packets were sent within about two seconds. There was then a gap of about 80 seconds before packet five because few HIF messages arrived while CarPlay was active. Packets five through twenty were sent after USB was unplugged, about 0.7–2 seconds apart.

No SPP receive event was observed in the probe's full-run receive path. The 300-message HIF trace contained no `0x6300`, `0x6302`, or new `0x6xxx` receive opcode in its captured window. The trace filled after only a few seconds, mainly with phonebook traffic, so it covered only the first three sends; it cannot rule out a different response opcode later in the run. The iPhone did not join the vehicle hotspot. USB iAP2 connection updates again contained profile ID `13`, whose meaning was unresolved at this point. The [redacted event extract](../../../evidence/phase-c/c2-v3-redacted.md) preserves the order and scope of these observations.

## Interpretation and next step

This run showed that neither repeated detection nor this link SYN produced an observed SPP reply in the tested sequence. The module's send confirmations established acceptance at the module interface; delivery to, and interpretation by, the iPhone remained open. The next experiment therefore checked the SPP transmit and receive path with a separate peer. The phone's profile ID `13` also remained unexplained.

The public `probe-v3` is an offline reconstruction from the retained prototype. Its binary differs from the private historical build used on the vehicle. The [offline verification record](../../../evidence/phase-c/c2-v3-offline-verification.md) lists checks on the public build separately from the vehicle result. After the historical run, a head-unit restart selected the original wireless adapter.
