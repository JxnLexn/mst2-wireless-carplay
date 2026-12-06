# Phase W1 — offline checks and redacted installation sequence

## Public-source offline rebuild, 7 December 2026

The translated public WMM source was built from the exact P0254 wireless-adapter executable with LLVM clang 23.1.7 and the pinned MIB STD2 WirelessBridge linker and patcher at commit `80e9e0cb7dd387e2fb97b7f142c7b941430209ff`. The result remained in private local output.

| Check | Result |
| --- | --- |
| Original input SHA-256 | Matched the P0254 profile |
| Selected hook | One, at the final EDCA copy in AP start |
| Original-file byte changes | 20, confined to the reused program header and one hook word |
| QNX note and extension references | Preserved and structurally verified |
| Public WMM build SHA-256 | `513e2d781ac4da5655cb1a086eaec5dabdebc02b7cb45a58e8e3de9f0f037732` |
| Earlier `probe`, `probe-v2`, `probe-v3`, `restore` hashes | Unchanged |
| Private file-set preparation | `wa.wmm` matched its build manifest |
| One-boot gate host test | Passed for stock, probe, restore, and WMM selections |

## Historical W1 installation, 20 November 2026

| Order | Observed event |
| --- | --- |
| 1 | User approved W1 with the original wireless adapter running |
| 2 | Private WMM copy and updated gate uploaded under temporary names |
| 3 | Hash checks and shell syntax check passed; files atomically moved into place |
| 4 | No one-boot selection present; dry-run gate decision was `stock` |

This is a selected event extract from the contemporaneous Phase C test plan, not a verbatim device log. The historical WMM executable and raw logs are private. The public offline build has different bytes from the historical copy.
