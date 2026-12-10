# Phase E0 — selected, redacted vehicle events

This table summarizes the contemporaneous private E0 record from 20 November 2026. It is not a verbatim service log. Module memory bytes, raw hex lines, device identifiers, credentials, and full captures are excluded.

| Stage | Observed event |
| --- | --- |
| E0a | Original wireless adapter running; no armed selection |
| E0b | Historical `adf2` copy and updated gate staged after approval; hashes and shell syntax checked; unarmed decision stayed stock |
| E0c | One-boot `adf2` selection consumed; read probe started after `0xa503` |
| Round 1 | 25 reads; cached dispatcher and uncached alias matched the same expected source; router table and handler matched their sources |
| Between rounds | User completed a hands-free call and started wired CarPlay; hotspot, hands-free, and wired CarPlay were reported normal |
| Round 2 | 21 reads; router table matched; 20 saved candidate windows unchanged |
| Round 3 | 21 reads; router table matched; 20 saved candidate windows unchanged |
| Completion | 67 reads total in about 15 minutes; no reported `0xa0fe`, wrong reply length, or observed timeout |
| E0d | User restarted; original wireless-adapter path running, armed selection absent, `adf2` copy inactive |

The comparisons cover the listed windows and the observed interval. No write operation or Apple IE insertion occurred in E0.
