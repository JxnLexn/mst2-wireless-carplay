# Phase V5 V2 — the iPhone answers on Wireless iAP

- **Performed:** 23 November 2026, one approved probe boot; iPhone connected by Bluetooth without USB
- **Result:** the Golf opened the iPhone's RFCOMM channel 1, and the iPhone answered the iAP2 detection sequence

About two minutes after start, hands-free and phonebook were connected. V5 substituted the next message-profile request with SPP. The WA delivered `BT_APPL_DEVICE_CONNECT_REQ function=0x1`; the radio module confirmed status zero and reported a connected SPP service. The V4 `system_busy` response did not recur. Hands-free, audio, and phonebook remained connected. The original message-profile attempts continued afterward at their usual interval and failed as before, so the anticipated manager wait state did not appear in this run.

The probe sent the six-byte iAP2 detection sequence `FF 55 02 00 EE 10`. Its TX confirmation succeeded, and the MIB received the same six bytes from the iPhone. The private iPhone HCI capture showed the Golf opening RFCOMM channel 1 (DLCI 2); the iPhone acknowledged the channel and returned the detection sequence. iPhone system logs identified the connection as **Wireless iAP**, recorded a successful profile connection, and showed `accessoryd` recognizing iAP2. The link was still reported as disconnected at the iAP2 layer.

A regular Bluetooth service teardown occurred later in the same boot. After hands-free reconnected, V5 made a second SPP substitution, and the iPhone again answered the detection sequence. This reproduced the channel and protocol response in the tested boot.

V5 stopped sending after its first received packet. Consequently, its scheduled link SYN never followed the iPhone's detection response. The run established two-way transport to the iPhone's Wireless iAP service and explained the earlier silence on the Golf's incoming SPP channel. Link negotiation, identification, authentication, and a wireless CarPlay session remained for later stages. The iPhone's separate “device not paired” log line was not resolved by V5.

The [redacted evidence](../../../evidence/phase-c/v5-vehicle-redacted.md) contains only selected protocol events. The raw HCI capture, iPhone diagnostics, device addresses, and full MIB logs remain private.
