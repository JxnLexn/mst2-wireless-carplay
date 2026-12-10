# V5 — selected, redacted vehicle events

This summarizes the private 23 November 2026 record. It is not a verbatim MIB or iPhone log. Bluetooth addresses, raw RFCOMM captures, iPhone diagnostic archives, phone data, and proprietary binaries are excluded.

| Stage | Observed event |
| --- | --- |
| V0 | Original WA running after restart; no `armed` selection |
| V1 | V5 copy uploaded, hashed, renamed, and left inactive |
| V2 first request | One `msg` request replaced with `function=0x1` SPP after hands-free and phonebook connected |
| Radio response | SPP request confirmed with status zero; connected-service set included SPP |
| iPhone channel | RFCOMM channel 1 opened and acknowledged |
| iAP2 detection | Golf sent `FF 55 02 00 EE 10`; iPhone returned the same six bytes; MIB received them |
| iPhone service logs | Wireless iAP connection succeeded; iAP2 protocol detected; link state still disconnected |
| Second attempt | After normal Bluetooth teardown and reconnection, channel 1 and detection response recurred |
| V5 limitation | Probe stopped after first received packet, before its link SYN |
| V3 return | Later V6 preflight found stock WA running without `armed` or probe log lines |

The result confirms a bidirectional Bluetooth iAP entry path in the tested conditions. It does not show a completed iAP2 link or Wireless CarPlay session.
