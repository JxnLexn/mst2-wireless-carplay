# Phase O3–O4 — map candidate RAM and cache constraints

- **Analyzed:** 20 November 2026, offline against the `X101A_D408` module image
- **Question:** where could temporary code reside, and how would the SH-2A caches affect it?
- **Vehicle action:** none in O3/O4

The [O2 table entry](o2-router-entry.md) supplied a potential single-word redirect. O3 and O4 examined the module's reset routine, initialization tables, RTOS pools, and cache setup before proposing any destination for that redirect. The analysis used the [offline inspection helper](../../../tools/re/ugzzf_sh.py) plus manual inspection of aligned references and register-built addresses in the private image. The helper does not certify that a memory range is unused.

## O3: memory candidate

The reset routine copies initialized data and code into SDRAM and clears separate regions before starting the RTOS. The mapped RAM code and initialized tables end at `0x1c124b30`. A packet-buffer region begins at `0x1c12a000`. Between them, the `0x1c124b30`–`0x1c12a000` window spans **21,712 bytes** and had no static reference found in the analyzed image. The RTOS-managed heap and task stacks were mapped elsewhere, below `0x1c0dd7a0`.

The proposed code window was `0x1c126000`–`0x1c127000`. It was a **candidate**, not proven free memory: indirect or runtime-built references could escape the static search. The reset routine does not clear this window, so a later read-only test should look for stability through AP start, hands-free use, and wired CarPlay rather than expect zero bytes. The earlier [D2](../phase-d/d2-d3-read-result.md) five-window check did not include this candidate.

## O4: cache behavior

The reset routine writes `0x909` to the SH-2A cache control register. In the analyzed configuration, instruction and data caches are enabled and the data cache uses write-back. The firmware itself addresses SDRAM through an uncached alias offset by `0x20000000`, including packet buffers and the boot stack. The candidate's uncached alias begins at `0x3c124b30`.

The derived design rules were to use the uncached alias for temporary code bytes and execution, while treating the [router table entry](o2-router-entry.md) as cached data because the router reads it through its cached address. The proposed code address was `0x3c126000`; the table entry remained at `0x1c1243f0`. Mixing the aliases could leave the instruction fetch or the router seeing stale data. These were **offline design constraints**, not a demonstrated patch.

## Next measurement

The planned E0 stage used `adf0` reads only. It would compare the cached dispatcher with the same location through its uncached alias, check the router table and `HipReq` handler against the image, and sample the candidate window repeatedly during normal functions. Even stable E0 samples could only support the free-RAM hypothesis; they would not prove every future workload safe. Write behavior and Apple IE transmission belonged to later separately controlled stages.

All addresses and conclusions here refer to the specific analyzed image. The repository contains neither that image nor raw memory dumps.
