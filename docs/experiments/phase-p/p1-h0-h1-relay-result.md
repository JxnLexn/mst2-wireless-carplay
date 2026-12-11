# Phase P1 H0–H1 — the stock MIB receiver reaches RECORD through the Mac relay

- **Historical vehicle run:** 5 December 2026
- **Starting point:** [P1 offline relay plan](p1-relay-offline-plan.md)
- **Vehicle changes:** none; the iPhone connected by USB to the Mac, and the Mac reached the MIB receiver through the Golf hotspot

H0 verified the original wireless adapter was running with no one-boot marker, the Mac could see `CarPlay._airplay._tcp` in the Golf hotspot, and the iPhone was attached to the Mac after a short wired CarPlay session at the Golf.

That preceding USB session at the Golf ended after about two seconds with `Interface carplay0 is not running; killing session` (`kConnectionErr`). The MIB's `_TimingReceiveResponse EHOSTDOWN` lines began before H1 and were likely leftovers from that ended USB session. They were not evidence of a fault introduced by the Mac relay.

In approved H1, the Mac completed transient pairing over the iPhone's USB link and forwarded decrypted RTSP to the unchanged MIB receiver. The MIB returned `200 OK` to `/auth-setup` with its MFi-SAP response. It accepted the first SETUP, answered `/info`, and returned `200 OK` to `RECORD`. The iPhone connected to the event port; timing UDP packets moved in both directions. The first SETUP did not contain `ekey` or `eiv`. The stock `/info` still reported the MIB's original feature bits, display dimensions, and audio formats. The [redacted event record](../../../evidence/phase-p/p1-h1-redacted.md) captures the sequence without identifiers or payloads.

The iPhone sent `TEARDOWN` immediately after RECORD, about nine milliseconds after the MIB's reply. The receiver logged session creation and finalization without a watchdog restart. This established that the stock plug-in could process `/auth-setup`, first SETUP, `/info`, and RECORD through the relay without an active USB iAP2 device at the MIB. It did **not** establish a complete CarPlay session or media streaming: the second SETUP with streams never arrived.

At this point the immediate iPhone abort could have involved the mismatched `/info` device ID, missing pairing bits in `/info`, or another receiver attribute. The subsequent iOS sysdiagnose identified missing HID devices as the concrete failure.
