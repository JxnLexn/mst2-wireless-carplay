# Phase S1: QNX runtime text patch

**Date:** 5 December 2026. **Evidence:** isolated QNX 6.5 QEMU guest using SDP `libc.so.3` and `procnto-smp`; separate offline inspection of the P0254T `sal.main` entry. **Vehicle status:** no runtime SAL patch was tested.

The [test source and QEMU build descriptions](../../../tools/qnx-so/rtpatch/qemu/README.md) use a small ARM `ET_EXEC` program linked at `0x100000`, analogous to `sal.main`. Its `target(7)` returns `8`. A preloaded library finds `target`, saves the first two instructions in a trampoline, redirects execution to a hook, and invalidates the instruction cache. A working patch changes the result to `1008`.

| Method | QEMU observation |
| --- | --- |
| `mprotect` the original text page writable | `EACCES` (13), both from the boot image and `/dev/shmem`. |
| Write through `/proc/self/as` | `ESRVRFAULT` (312). |
| Copy the text page, recreate it at the same address with private anonymous `mmap(MAP_FIXED)`, restore the bytes, patch, then set RX | Worked in both locations. |

The patched process returned `1008`; a parallel process using the same executable still returned `8`. Runs without preload returned `8` afterward. The effect was local to the patched process. In an initial failed run, replacing 8 KB also replaced a data page containing dynamic-linker state. Restoring RX permissions then caused a linker `SIGSEGV`. The corrected experiment replaces only text pages touched by the patch words.

Offline inspection found the proposed `carPlayCreated` entry at `0x1871cc` in the middle of `sal.main` text. Its first two ARM instructions are `mov ip, sp` and `push {r4, r5, r6, r7, fp, ip, lr, pc}`. Neither is PC-relative, so a trampoline can relocate them. The saved PC in the stack frame then names the trampoline, which affects backtraces. The function also has C++ exception cleanup; a future guard would jump into the trampoline rather than add a new call frame without unwind data.

**Interpretation:** the private-page approach supplied a plausible process-local hook mechanism for the proposed null-service guard. The vehicle's own libc, kernel, and file mapping remained untested at this point. HMI startup, iAP2 path selection, and session teardown were separate open questions.
