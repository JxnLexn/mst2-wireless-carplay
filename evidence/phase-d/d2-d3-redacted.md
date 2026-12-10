# Phase D2–D3 — selected, redacted vehicle result

This event extract follows the contemporaneous D test record from 20 November 2026. It is not a verbatim module log. Returned firmware bytes, private device identifiers, credentials, and raw service output are excluded.

| Order | Observed event |
| --- | --- |
| 1 | Approved one-boot `adf` selection consumed; read-probe process running |
| 2 | Probe registered `adf0` request and reply in WLAN HIF group 10 |
| 3 | WLAN responses reached `ParseMessage`; `0xa503` AP-start response triggered read 1 |
| 4 | Read 1: Flash `0x18010118`, 16 bytes — match |
| 5 | Read 2: Flash `0x183718d8`, 64 bytes — match |
| 6 | Read 3: RAM `0x1c110178`, 64 bytes — match to expected Flash copy |
| 7 | Read 4: RAM `0x1c112a5c`, 32 bytes — match to expected Flash copy |
| 8 | Read 5: RAM `0x1c1243a4`, 64 bytes — match to expected initial table bytes |
| 9 | Five replies completed within one second; no `0xa0fe`, wrong length, or observed timeout |
| 10 | Hotspot, Telnet, Bluetooth hands-free, and wired CarPlay worked in user checks during this boot |
| 11 | D3 restart: original wireless adapter running, `armed` absent, no probe lines in that boot |

The five matches cover only the listed windows. D2 used the `adf0` read command; the public record contains no returned memory bytes.
