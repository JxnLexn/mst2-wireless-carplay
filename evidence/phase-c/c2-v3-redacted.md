# Phase C2 v3 — selected, redacted event sequence

This event extract is derived from the private vehicle logs and contemporaneous Phase C test record for the approved run on 19 November 2026. It is not a verbatim service log. Bluetooth addresses, phone and vehicle identifiers, Wi-Fi credentials, raw iAP2 logs, and unrelated phone data are excluded.

| Order | Observed event |
| --- | --- |
| 1 | One-boot v3 probe selected; module `0x6205` response status `0` |
| 2 | USB CarPlay moved `Idle → Connecting`; iPhone opened SPP |
| 3 | Mixed vehicle disconnect changed `0x23 → 0x22`; SPP remained connected |
| 4 | Probe sent the first four packets within about two seconds, alternating six-byte detection and 29-byte link SYN |
| 5 | Module confirmed outbound packets with `0x6200` status `0` and `0x6301` value `0` |
| 6 | About 80 seconds passed before packet five; the send check ran only after incoming HIF messages |
| 7 | After USB was unplugged, packets five through twenty were sent about 0.7–2 seconds apart; SPP stayed connected |
| 8 | Full-run SPP receive path reported zero incoming bytes; the early 300-message HIF trace showed no SPP receive opcode |
| 9 | iPhone did not join the hotspot; USB iAP2 connection update reported profile ID `13` |
| 10 | Head-unit restart selected the original wireless adapter and consumed the one-boot selection |

The 300-message HIF trace filled early, largely with phonebook traffic. Its absence of another `0x6xxx` opcode applies only to that captured window. The module-side send confirmations do not establish iPhone delivery.
