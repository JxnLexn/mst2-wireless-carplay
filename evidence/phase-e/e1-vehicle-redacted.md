# Phase E1 — selected, redacted vehicle events

This summary comes from the contemporaneous private E1 record of 20 November 2026. It is not a verbatim service log. The original 256-byte RAM window, raw memory replies, private identifiers, and full logs are excluded.

| Stage | Observed event |
| --- | --- |
| E1a | Original wireless adapter running, with no armed selection |
| E1b | Historical `adfw` copy and updated gate staged after approval; hashes and shell syntax checked; unarmed start remained stock |
| E1c start | One-boot `adfw` selection consumed; cached and uncached dispatcher matched the expected image; 256-byte target baseline saved |
| Write A | `adf4` status 0; readback showed `0xc35a3ca5` at the target and unchanged neighboring bytes |
| Write B | `adf4` status 0; readback showed `0x3ca5c35a` at the target and unchanged neighboring bytes |
| Restore | `adf4` status 0; full target window matched its saved original bytes |
| Controls | Router table matched its image source; after about 300 seconds, target window and router table matched again |
| Completion | 12 requests including three writes; no reported `0xa0fe`, wrong reply length, or observed timeout; hotspot, hands-free, and wired CarPlay reported normal |
| O8 observation | Target baseline matched the E0 baseline across the intervening MIB restart; module reset behavior remained to be checked |
| E1d | User restarted; original wireless-adapter path running, armed selection absent, `adfw` copy inactive |

The restored original word and this one-boot test do not imply that a later failed write would automatically roll back. The reset question was handled in a later read-only stage.
