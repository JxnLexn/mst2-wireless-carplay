# Phase C2 v2 — selected, redacted event sequence

This event extract is derived from the private vehicle logs and contemporaneous Phase C test record for the approved run on 19 November 2026. It is not a verbatim service log. Bluetooth addresses, phone and vehicle identifiers, Wi-Fi credentials, raw iAP2 payloads, and unrelated phone data are excluded.

| Order | Observed event |
| --- | --- |
| 1 | One-boot `probe-v2` selected; module `0x6205` response status `0` |
| 2 | Wired CarPlay moved `Idle → Connecting`; iPhone SPP authorization requested and accepted |
| 3 | SPP connected; probe sent the fixed six-byte detection sequence; module response `0x6301` value `0` |
| 4 | Vehicle issued a mixed local disconnect; hook changed mask `0x23 → 0x22` |
| 5 | Hands-free and phonebook disconnected; SPP stayed connected (`connected_services=0x1`) |
| 6 | Wired CarPlay operated during an approximately five-minute observation; SPP RX remained at zero bytes |
| 7 | USB unplugged; SPP remained connected, normal phone services reconnected, SPP RX remained at zero bytes |
| 8 | USB iAP2 connection update reported profile ID `13`; meaning unresolved |
| 9 | After a head-unit restart, the original wireless adapter ran; the one-boot selection was consumed |

The `0x6301` value is a module-side send confirmation. This extract makes no claim that the iPhone received or interpreted the probe's bytes.
