# QNX 6.5 preload runtime check in QEMU

- **Historical test:** 5 December 2026, after the user's approval
- **Starting point:** [offline QNX `.so` build](qnx-preload-feasibility.md)
- **Environment:** isolated QEMU ARM guest with original QNX 6.5 loader and libc; no vehicle change

The previously built generic `hook_probe.so` was loaded in a minimal QNX 6.5 ARM boot image. Without `LD_PRELOAD`, the test function returned `8`. With the library preloaded, its constructor ran, `dlsym(RTLD_NEXT, "target_b")` found the original, and the wrapped function returned `1008`. Both runs exited successfully. A factory QNX `libm.so.2` preload served as an additional loader control.

The valid comparison used two separate test-program copies, each started once. Earlier attempts to run the same program twice from the boot image failed because it was no longer accessible after its first start; that was a test-harness issue rather than a preload result. The QNX host tools were run in Docker, while the QNX guest had no network access.

This confirmed constructor execution, symbol overriding, and `RTLD_NEXT` for the **generic library under the QNX 6.5 QEMU environment**. The test did not load `sal.main`, a CarPlay pairing library, or the head unit's own libc. No QNX binaries, boot image, or SDK components are redistributed in this repository.
