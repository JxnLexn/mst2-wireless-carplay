# Phase D0–D1 — offline checks and redacted installation sequence

## Public-source offline rebuild, 10 December 2026

The public read-probe source was built privately from a user-supplied exact P0254 wireless-adapter executable and the UGZZF `X101A_D408` module image. The image was 3,751,536 bytes with SHA-256 `4a9c8bbdc61763fc3080368ed093ace13378f85da63f4f3ddb08c93d8a009933`. Its extracted expected-byte header stayed in the private build output.

| Check | Result |
| --- | --- |
| P0254 executable and UGZZF image hashes | Matched their pinned profiles |
| Five generated expected windows | Matched the supplied module image; embedded in the private extension |
| Original-file byte changes | 23, limited to a reused program header and two hook words |
| Extension branches and absolute references | Inside the extension or the selected P0254 profile |
| Send call in public source | One `BuildAndQueueMessage`, with `OPC_ADF0` |
| Public read-probe build SHA-256 | `2a65b5458c7a9fb6efdffd8457bbcf989829955fd609d084ec84b872ae39acf6` |
| Earlier probe, restore, and WMM build hashes | Unchanged |
| Private installation file set | `wa.adf` matched its manifest |
| One-boot gate host test | `adf` selected once; next start selected stock |

The build used LLVM clang 23.1.7 and the pinned MIB STD2 WirelessBridge linker and patcher at commit `80e9e0cb7dd387e2fb97b7f142c7b941430209ff`. The public reconstruction differs in bytes from the historical privately installed read probe. The generated header, patched executable, and module image remain private.

## Historical D0–D1, 20 November 2026

| Step | Observed event |
| --- | --- |
| D0 | Original wireless adapter running; no `armed` selection |
| D1 | User approved installation of the read probe and updated gate |
| D1 | Temporary uploads, hash checks, shell syntax check, then move into place completed |
| D1 dry run | Gate chose the original executable with no armed selection |

This is a selected event extract from the contemporaneous D test plan, not a verbatim device log. No D2 memory-result bytes are included here.
