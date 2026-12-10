# Phase E0 preparation — a three-round read-only L2 probe

- **Prepared:** 20 November 2026, following [O3/O4](../phase-o/o3-o4-memory-and-cache.md)
- **Type:** offline build and verification of a proposed vehicle read test
- **Vehicle action at this stage:** none

The [O2](../phase-o/o2-router-entry.md) router entry and [O3/O4](../phase-o/o3-o4-memory-and-cache.md) memory/cache map were static findings. E0 was designed to check selected locations on the actual module with `adf0` before any write stage.

## L2 read list

The [public source](../../../tools/wcp-bt/wcp_adf2.c) sends these reads sequentially, with one request outstanding and no retry:

| Entries | Address or range | Length each | Rounds | Purpose |
| --- | --- | ---: | --- | --- |
| 1–2 | `0x1c110178`, then `0x3c110178` | 64 | 1 | Required cached and uncached dispatcher comparison against the same Flash source |
| 3 | `0x1c1243ec` | 124 | 1–3 | Router table, including the `HipReq` entry, compared with its initial Flash source |
| 4 | `0x1c11d3d8` | 64 | 1 | Original `HipReq` handler compared with its Flash source |
| 5 | `0x1c0e2b10` | 16 | 1 | Task identifiers for information |
| 6 | `0x3c124c00` | 256 | 1–3 | First whole candidate window |
| 7–22 | `0x3c126000`–`0x3c126f00` | 256 | 1–3 | Consecutive windows across the proposed 4 KiB code area |
| 23–24 | `0x3c128000`, `0x3c129f00` | 256 | 1–3 | Two more candidate windows |
| 25 | `0x3c13f000` | 256 | 1–3 | Boot-stack fallback candidate |

The first two reads are required matches. A mismatch stops the probe before it reads any candidate alias. The table and handler comparisons are reported, while the 20 candidate windows are saved in round 1 and compared with rounds 2 and 3. Round 1 starts after AP-start response `0xa503`; rounds 2 and 3 become eligible at 300 and 900 seconds after round 1. Timing is checked when HIF traffic arrives, so a quiet module may start a later round late. The maximum is 25 + 21 + 21 = **67 reads**, each at most 256 bytes. The probe stops on `0xa0fe`, a bad length, or an observed ten-second timeout. It sends `0xadf0` only.

## Offline verification and staging

The historical private build passed structural verification, a dummy-executable gate test, and 28/28 simulator checks. The public reconstruction uses English log text and therefore has different binary hashes. It was independently built from the exact locally held input images, structurally verified, and passed the same 28/28 simulator scenarios plus the gate test. The [bounded verification record](../../../evidence/phase-e/e0-offline-verification.md) lists the checks without image bytes.

The public [builder and test commands](../../../tools/README.md) require a user-supplied exact P0254 wireless-adapter executable, the matching `X101A_D408` module image, and the attributed upstream checkout. Expected Flash bytes are generated only in the private build output. The public start gate recognizes `adf2` and consumes its one-boot selection before launching the copy. A vehicle installation or selection is a separate action; the recorded E0 vehicle result follows in the next historical stage.
