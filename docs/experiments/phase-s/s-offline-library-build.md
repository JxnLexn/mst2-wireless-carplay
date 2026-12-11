# Phase S: first SAL-side library build

**Date:** 5 December 2026. **Evidence:** host test T1, static verifier T4, and historical QNX 6.5 QEMU tests T2/T3. **Vehicle status:** the Phase S library had not been installed or run on the MIB.

The first [Part S source snapshot](../../../tools/wcp-sal/README.md) implemented a process-specific `LD_PRELOAD` library. It checked the expected original P0254T instruction words before patching, intercepted `accept`/`close`, identified a wireless control connection by the local AirPlay port and Wi-Fi address, and sent HMI `Connected` before returning that connection to the stock receiver. It waited up to two seconds for the HMI start hook. The guard initialized the missing iAP2 service object before `carPlayCreated`; a worker handled a closed control connection and a newly appearing USB endpoint. `Started` was optional. Configuration switches defaulted off.

This build differed from the first S plan in two ways. The wait occurred in the `accept` wrapper, leaving `read` and `select` untouched. The hooks ran before the original function, posting cleanup messages asynchronously where needed. `_cmdname` identified `sal.main` because `/proc/self/exefile` was empty in the QNX 6.5 guest. All QNX ARM build paths added `-mno-unaligned-access` after the guest exposed a `SIGBUS` on unaligned access.

| Check | Historical result |
| --- | --- |
| T1 host session simulation | 50/50 assertions. ThreadSanitizer reported races in counters of the test fixture; that is a limitation of the fixture result. |
| T2 QNX 6.5 QEMU SAL simulator | 21/21 session-flow checks and 4/4 hook-only checks; separate process-name, boot-image, and no-preload controls passed. |
| T3 QEMU mismatched instruction word | 4/4 checks; the library declined the patch and the simulated process continued. |
| T4 static verification | 85/85 in the original environment, including imports against both SDP and MIB libc. The curated public verifier requires user-supplied binaries. |

For this public reconstruction, the host suite again passed 50/50 and the QNX shared library built with clang/lld. The public verifier passed 84/84 with the original SAL and SDP libraries supplied locally; the optional MIB libc comparison was unavailable in this run. The QEMU guest was not rerun here because its private boot inputs and Docker runtime were unavailable. Those are distinct evidence levels.

**Historical limitation:** this first source snapshot uses `0x187164` as its A hook, following the 5 December teardown interpretation. Later analysis found that address to be a failure handler, not normal finalization. Treat this code as an archived offline prototype. It is not a validated vehicle library or a complete Wireless CarPlay implementation.
