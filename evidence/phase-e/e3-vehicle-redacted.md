# Phase E3 — selected, redacted vehicle events

This summarizes the private 21 November 2026 record. It is not a verbatim service log. The SSID, BSSID, device address, generated IE, raw frame bytes, RAM windows, patched executable, and full logs are excluded.

| Stage | Observed event |
| --- | --- |
| E3a | Original WA running, no armed selection, E2 start gate present |
| E3b preflight | 20/20 pings received at each of 56, 1,472, and 4,000-byte payloads |
| E3b staging | `wa.adfe` and updated gate uploaded; hashes and shell syntax checked; unarmed dry run selected stock |
| E3c preparation | One-boot selection consumed; 168/168 code writes status zero; readback and stock router table matched |
| E3c entry | Hook queued one word before AP start; `0x1c1243f0 := 0x3c126000` confirmed status zero |
| K1 at 0 s | Calls 19; `0x0318` 1; frames extended 0; rejected 1 |
| K2 at 60 s | Calls 41; `0x0318` 2; frames extended 2; rejected 1 |
| K3 at 300 s | Calls 109; `0x0318` 4; frames extended 6; rejected 1 |
| Passive capture | Target BSSID: 274 beacons, 111 probe responses; strict parser found Apple IE in 274/274 and 110/111 respectively; one probe response truncated |
| Function checks | Hotspot, Bluetooth hands-free, and wired CarPlay worked during the E3 boot |
| iPhone observation | Manual hotspot join; no observed `_airplay._tcp` query, `_carplay-ctrl._tcp` announcement, or MIB AirPlay receiver connection |
| E3d | Long-press MIB restart selected stock WA; no armed selection; E3 copy inactive |

The live run ended after K3. K4–K6 were not performed on the vehicle. The capture establishes on-air IE transmission; the iPhone observation establishes only that this IE did not by itself trigger a wireless CarPlay session in the tested conditions.
