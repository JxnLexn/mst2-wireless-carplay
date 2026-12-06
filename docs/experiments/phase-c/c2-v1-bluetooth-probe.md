# Phase C2 v1 — first Bluetooth probe on the vehicle

- **Performed:** 19 November 2026, two approved vehicle runs
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T
- **Result:** the module accepted the SPP service-UUID request and the iPhone opened SPP during wired CarPlay startup; the vehicle disconnected SPP after about two seconds

[C0–C1](c0-c1-start-gate.md) established an inactive start gate. C2 v1 armed the [B2 `probe` behavior](../phase-b/b2-bluetooth-prototype.md) for a single boot. This was the first live check of the module command and the phone's SPP response. The user approved each run. After the armed boot, a further restart selected the original wireless adapter.

## First run

The probe ran for one boot. The module responded to the `0x6205` service-UUID request with status `0`, using a 128-bit service UUID for SPP instance 0. During a fresh Bluetooth pairing without USB, the phone connected its normal hands-free and audio profiles but did not open SPP to the Golf. The vehicle's service discovery did see an SPP service offered by the phone; its precise role remained a hypothesis at this point.

When wired CarPlay started, the iPhone initiated an SPP connection to the Golf. The Bluetooth service approved the authorization request, then reported SPP connected. The probe sent the six-byte iAP2 detection sequence `FF 55 02 00 EE 10`; the module confirmed the send. About 1.8 seconds later, the **vehicle** requested a local disconnect of SPP together with hands-free and phonebook services as it entered CarPlay mode. The probe recorded zero received bytes before that disconnect. The module also emitted `0x6301`, for which this first probe had no registered handler; its meaning was not yet confirmed.

An application-watchdog restart occurred later in the first run. The watchdog report named a roughly nine-second `displaymanager` stall; other application threads were delayed, and `swdownload` was using CPU. It did not name the wireless adapter as the stalled process, and the retained core dump was for `displaymanager`. These records do not establish whether the probe contributed to the restart. After the restart, the original wireless adapter ran again.

## Repeat run

The user approved a second run with a battery charger connected. The module again accepted `0x6205`. The iPhone opened SPP in the same second as wired CarPlay began connecting; the probe sent the detection sequence and again received no bytes. The vehicle disconnected SPP and the other phone profiles about two seconds later. After unplugging USB, the phone reconnected hands-free but did not reopen SPP in that observation. No watchdog restart occurred in this run.

The [selected, redacted event sequence](../../../evidence/phase-c/c2-v1-redacted.md) keeps the two runs and the watchdog observation separate. It omits Bluetooth addresses, raw device logs, core dumps, and unrelated phone data.

## Interpretation and next step

The live result confirmed two B2 assumptions for this P0254 module and phone pairing: `0x6205` was accepted, and the iPhone could initiate SPP to the Golf. This run did not establish an iAP2 byte stream over that link. The short connection lifetime was a concrete obstacle to observing any reply, because the vehicle's ordinary CarPlay handoff disconnected SPP.

At this point it was a hypothesis that the iPhone's SPP attempt was triggered by the Bluetooth transport announced earlier in the USB iAP2 identification. The next probe version tested whether SPP could remain connected through the handoff. The first run's watchdog event remained an unresolved observation rather than a proven consequence of the probe.

The public [B2 source](../../../tools/wcp-bt/wcp_bt.c) reconstructs the original probe's behavior from a later retained source version. Its output binary is not the historical C2 v1 binary; the vehicle runs described here were performed with the private historical build.
