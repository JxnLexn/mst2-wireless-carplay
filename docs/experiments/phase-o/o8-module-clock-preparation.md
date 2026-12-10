# Phase O8 preparation — compare the module clock with a new MIB boot

- **Prepared:** 20 November 2026, following the [E1 result](../phase-e/e1-vehicle-result.md)
- **Question:** does the long-press MIB restart also restart the UGZZF module and rerun its reset code?
- **Vehicle action at this stage:** none

E1 restored its saved word, but the same 256-byte candidate window had appeared in E0 and E1 across a MIB restart. That observation did not establish whether the module itself restarted. The module's reset routine copies RAM code and the router table from Flash. O8 therefore needed a clock that starts near module boot, independent of the retained candidate-window contents.

Offline disassembly identified the RTOS `SYSTIM` counter in the cached kernel time block at `0x1c04feb8`: a 32-bit low part at offset 24 and a 16-bit high part at offset 28, both big-endian. The timer handler increments the low part on each tick and carries into the high part. Its actual tick rate was an experimental question.

## Fixed read sequence

The [public source](../../../tools/wcp-bt/wcp_adft.c) registers only `adf0` and sends at most five sequential reads after AP-start response `0xa503`:

| Read | Address | Length | Timing and purpose |
| ---: | --- | ---: | --- |
| 1 | `0x1c110178` | 64 | Required dispatcher comparison with the image before reading the clock |
| 2–3 | `0x1c04feb8` | 32 | Two immediate clock samples in round 1 |
| 4 | `0x1c04feb8` | 32 | Round 2, eligible at least 300 seconds after round 1 |
| 5 | `0x1c04feb8` | 32 | Round 3, eligible at least 900 seconds after round 1 |

The probe also records milliseconds since WA registration. The differences between `SYSTIM` samples determine the tick rate. Comparing the first module uptime with WA elapsed time then tests whether the module started near the current MIB boot. A steady near-millisecond rate and a small module-to-WA age offset would support a new module boot. The comparison applies to the long-press restart used in this experiment; it does not identify whether power cycling, the SDIO driver, or WA startup caused the module reset.

Only one request is outstanding at a time, with no retry. A dispatcher mismatch, `0xa0fe`, wrong reply length, or observed ten-second timeout stops further reads. No uncached alias or write command is used.

## Offline verification

The historical private build passed structural verification, the one-boot gate test, and 21/21 host-simulator checks. The public reconstruction uses English logging and has a different binary hash. It was built from exact locally held inputs, passed structural verification and 21/21 host checks, and its offline file-set selection was checked. The [bounded check record](../../../evidence/phase-o/o8-offline-verification.md) lists the cases without image bytes.

The build commands are in the [tools guide](../../../tools/README.md). The exact module image, generated expected-byte header, patched executable, and simulator's raw output remain private. The historical T0–T3 vehicle observations follow as separate stages.
