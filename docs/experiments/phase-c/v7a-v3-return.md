# Phase V7a V3 — return to the original adapter

- **Historical vehicle check:** 23 November 2026
- **Previous result:** [iOS accepted Bluetooth identification](v7a-v2-identification-result.md)

After the V2 measurement, the user restarted the MIB with its physical button. The read-only status check then showed the original wireless adapter running from its original path, no `armed` marker, and no new `WCP_BT` log lines. The recorded start count for the staged probe remained at 16; the last entry was the V2 boot. The V7a file remained staged but inactive.

This verifies the one-boot selection path returned to stock. The V3 check did not individually exercise hands-free calling, the hotspot, or wired CarPlay after the restart. The result remains an identification and authentication-boundary finding, not a complete Wireless CarPlay session. Further authentication work belongs to a separately reviewed V7b stage.
