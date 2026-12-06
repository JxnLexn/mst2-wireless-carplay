# Redacted ARP timeline — manual hotspot observation

Source: 16 read-only `arp -an` snapshots from the test head unit on 19 November 2026. Times are local capture-file timestamps (CET). Entries are limited to `wlan0`. Stable aliases replace IP and MAC addresses; each alias is assigned when its IP first appears.

| Snapshot | Time (CET) | `wlan0` entries | Stable aliases |
| --- | --- | ---: | --- |
| 01 | 19:43:46 | 2 | client-1, client-2 |
| 02 | 19:44:01 | 2 | client-1, client-2 |
| 03 | 19:44:16 | 2 | client-1, client-2 |
| 04 | 19:44:32 | 3 | client-1, client-2, client-3 |
| 05 | 19:44:47 | 3 | client-1, client-2, client-3 |
| 06 | 19:45:02 | 3 | client-1, client-2, client-3 |
| 07 | 19:45:17 | 3 | client-1, client-2, client-3 |
| 08 | 19:45:32 | 3 | client-1, client-2, client-3 |
| 09 | 19:45:47 | 3 | client-1, client-2, client-3 |
| 10 | 19:46:02 | 3 | client-1, client-2, client-3 |
| 11 | 19:46:17 | 4 | client-1, client-2, client-3, client-4 |
| 12 | 19:46:32 | 3 | client-1, client-2, client-3 |
| 13 | 19:46:47 | 3 | client-1, client-2, client-3 |
| 14 | 19:47:02 | 3 | client-1, client-2, client-3 |
| 15 | 19:47:17 | 3 | client-1, client-2, client-3 |
| 16 | 19:47:32 | 3 | client-1, client-2, client-3 |

`client-3` first appeared at 19:44:32, following the manual hotspot connection. `client-4` appeared in one snapshot at 19:46:17.
