# Phase V6 V2 — Bluetooth iAP2 link reaches identification

- **Performed:** 23 November 2026, one approved probe boot with the iPhone connected by Bluetooth
- **Result:** iOS reported the iAP2 link connected and sent `StartIdentification`

V6 replaced one message-profile request with outgoing SPP, as in V5. The iPhone returned the detection sequence on RFCOMM channel 1. V6 then sent its link SYN; the iPhone answered with SYN+ACK, acknowledging the probe's packet sequence number `0x24`. V6 sent an ACK containing the iPhone's sequence number. The module confirmed these transmissions with status zero.

Next, the iPhone sent the session-1 control message `StartIdentification` (`0x1D00`). The private USB reference showed the same type of request immediately after link establishment. V6 only logged it and sent no acknowledgement. The iPhone repeated the request at about two-second intervals, 31 transmissions in the observed window, then stopped. SPP, hands-free, audio, and phonebook remained connected during that observation.

The private iPhone diagnostics agreed with the channel-1 capture. `bluetoothd` reported a successful Wireless iAP connection. `accessoryd` recognized iAP2 and later logged **`Link state changed! (Connected: 1)`**. It then began creating required features and checked its MFi certificate cache. The available log showed no subsequent identification completion or link teardown. An iPhone alert was not specifically checked during this run; the record supports only that none was observed.

V6 therefore established the Bluetooth iAP2 link on this unit and located the next protocol step: the accessory must answer `StartIdentification` with suitable identification information. Authentication could follow, but its exact Bluetooth sequence was not measured in V6. The [redacted evidence](../../../evidence/phase-c/v6-vehicle-redacted.md) summarizes selected events without raw diagnostic archives or device identifiers.
