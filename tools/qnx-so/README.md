# QNX 6.5 ARM shared library using clang and lld

This is the historical offline build experiment from 5 December 2026. It
produces a small `hook_probe.so` for ARMv7 QNX without a QNX SDK or proprietary
header files. The [feasibility report](../../docs/experiments/phase-g/qnx-preload-feasibility.md)
explains the evidence and its limits.

```sh
OUT=/path/to/a/new-private-build-directory sh tools/qnx-so/build.sh
```

- Requires Homebrew LLVM (`clang`) and `ld.lld`.
- `mkstub.py` creates a link-time `libc.so.3` stub containing only symbol names.
  The QNX loader resolves those names against the real libc at runtime.
- `qnx_so.ld` defines the observed load and dynamic segment shape.
- `setflags.py` sets ARM ELF `e_flags` to the observed QNX value.
- `hook_probe.c` wraps a generic `target_b` test function and calls the next
  definition through `dlsym(RTLD_NEXT, ...)`.

The original step checked binary shape and linker behavior. The later QEMU step
tested loading separately. This `.so` is a generic hook test, not a CarPlay
pairing implementation.
