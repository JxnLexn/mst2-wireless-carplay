# Phase E2 preparation — place an IE pre-handler in module RAM

- **Prepared:** 20 November 2026, after the [O8 module-reset test](../phase-o/o8-t2-t3-result.md)
- **Question:** can the module accept and retain an entire 672-byte pre-handler in the candidate RAM window while its router dispatch table remains unchanged?
- **Vehicle action at this stage:** none

E0 found a stable candidate window, E1 confirmed one aligned `adf4` write through its uncached alias, and O8 showed that a long-press MIB restart boots the module RTOS anew and restores its code and dispatch table from Flash. E2 used those findings to prepare a larger, bounded write-and-readback test. Its pre-handler was present as **data**; E2 did not route any message to it.

## Pre-handler and private inputs

The [SH-2A builder](../../../tools/wcp-bt/ieh.py) uses the small [assembler and emulator](../../../tools/wcp-bt/sh2a.py) to generate 672 bytes at `0x3c126000`. The code is intended for a later stage: on a matching `MLME-ADD-TEMPLATE` message (`0x0318`), it would check a beacon and, when present in that message, a probe response, allocate a larger buffer, append a 71-byte Apple information element, update lengths and pointers, free the old buffer, and continue into the stock handler. It checks frame type, frame length, pointers, and the signal's `DATAREF` length. A frame already ending in the IE is left alone. Whether this code works when executed by the real module was outside E2.

The IE layout follows an observed reference adapter's element and contains a Bluetooth address in two TLVs. The public builder accepts that address and three ASCII labels through a **private** JSON file. It requires the same 71-byte layout used in E2. The public source contains neither the Golf address nor the generated IE or module binary. The [logic test](../../../tools/wcp-bt/test_ieh.py) uses synthetic values and checks the emitted instructions with Capstone and a separate emulator; its historical counterpart passed 39/39 checks.

## Probe sequence

The [E2 WA extension](../../../tools/wcp-bt/wcp_adfc.c) begins after the first `0xa503` AP-start response. Only one request is outstanding at a time.

| Steps | Action | Required observation |
| --- | --- | --- |
| 1–3 | Read cached dispatcher, its uncached alias, and router table | All match the recorded module image before writing |
| 4–6 | Read three 256-byte windows from `0x3c126000` | Save the baseline |
| 7 | Send 168 sequential `adf4` word writes to `0x3c126000`–`0x3c12629f` | Every reply has status zero |
| 8–11 | Read the three windows and router table | Code bytes match, trailing bytes match baseline, and table remains stock |
| 12–15 | Read the three windows and table at least 300 seconds later | Same result |

The full successful run has 182 requests, including 168 writes. A mismatch, `0xa0fe`, nonzero status, wrong reply length, or observed ten-second timeout stops further requests. If a failure interrupts step 7, part of the code could remain in unused RAM. The probe never writes the router entry at `0x1c1243f0`, so that partial code has no planned execution path.

## Offline checks and limits

The historical private build passed its structural checks, 39/39 pre-handler logic checks, 26/26 host-simulator checks, and start-gate tests. The published source is an English reconstruction with private values supplied at build time; its bytes and hash differ from the historical artifact. The [public verification record](../../../evidence/phase-e/e2-offline-verification.md) reports its checks separately. Host simulation checks sequencing and error stops, while the structural verifier checks the generated code and fixed write list in the patched executable. These checks do not substitute for the later E2 vehicle observation or establish that the pre-handler will run correctly in E3.
