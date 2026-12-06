# Phase C2 v1 — selected, redacted event sequence

This sequence is derived from the private vehicle logs and the contemporaneous Phase C test record for two approved runs on 19 November 2026. It is an event extract, not a verbatim copy of the full service log. Bluetooth addresses, device identifiers, raw packets other than the fixed detection sequence, and core-dump content are excluded.

| Order | First run | Repeat run |
| --- | --- | --- |
| 1 | `probe` selected for one boot | `probe` selected for one boot |
| 2 | `0x6205` service-UUID response: status `0` | `0x6205` response: status `0` |
| 3 | Fresh Bluetooth pairing without USB: normal phone profiles, no incoming SPP | Wired CarPlay start observed |
| 4 | Wired CarPlay start → SPP authorization approved → SPP connected | iPhone opened SPP in the same second as CarPlay connection start |
| 5 | Probe sent `FF 55 02 00 EE 10`; module confirmed send | Probe sent detection sequence; module reported `0x6301` |
| 6 | Vehicle disconnected SPP with other phone services after about 1.8 s; RX: 0 bytes | Vehicle disconnected SPP after about 2 s; RX: 0 bytes |
| 7 | Application watchdog restarted the MIB after a `displaymanager` stall; later boot used original adapter | No watchdog restart; after unplugging USB, hands-free returned without SPP |

The watchdog report did not identify the wireless adapter as the stalled process. The event's cause was left open. The repeated SPP sequence supports the connection and disconnect findings independently of that event.
