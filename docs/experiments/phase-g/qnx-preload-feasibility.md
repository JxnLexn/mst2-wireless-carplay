# QNX 6.5 preload feasibility for the CarPlay receiver

- **Historical offline analysis:** 5 December 2026
- **Starting point:** [receiver feature analysis](receiver-feature-analysis.md)
- **Scope:** P0254T binaries, a generic QNX ARM shared-library build, and publicly described receiver hooks

The factory `cpu.conf` already sets `LD_PRELOAD` for the HMI and a MirrorLink service. The SAL service did not use it, but its start command offered the same one-boot selection approach used earlier for the wireless adapter. The local QNX libc and loader evidence also exposed `LD_PRELOAD` and `RTLD_NEXT`. This established a plausible loading path without replacing the receiver libraries.

A small [clang/lld build](../../../tools/qnx-so/README.md) produced an ARMv7 shared object with the observed QNX shape: two load segments, a dynamic segment and ARM exception index, `e_flags=0x5000002`, SysV `DT_HASH`, and a constructor. Its link-time libc stub contains only symbol names. The generic hook wraps `target_b` and calls the next definition with `dlsym(RTLD_NEXT, ...)`. The public build was repeated from source and its ELF headers were inspected. At this historical step the library had **not** yet been loaded by QNX; that question was tested later in QEMU.

The static receiver comparison found the relevant exported functions in the P0254T AirPlay and support libraries and PLT-based calls that a preload wrapper could intercept. Several object offsets matched the referenced MIB2 High implementation, while other session offsets and function fingerprints remained unverified for P0254T. The stock `libcrypto.so.2` supplied SHA-512, HMAC, big-number arithmetic, and AES, but lacked the complete modern pairing set. Open crypto code could supply ChaCha20-Poly1305, X25519, Ed25519, and HKDF. A rough Cortex-A9 cost estimate suggested that software decryption was plausible; no throughput measurement on this head unit supported a performance claim.

The analysis identified a build and hook route. It did not establish iPhone pairing compatibility, receiver session setup, audio/video processing, or behavior on the actual MIB kernel and libc.
