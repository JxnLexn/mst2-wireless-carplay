# P0 pairing core for the CarPlay receiver

This is the historical offline P0 core. [`wcp_core.c`](wcp_core.c) and
[`wcp_core.h`](wcp_core.h) implement transient SRP-6a 3072/SHA-512 pairing,
TLV8 M1–M4, and an HKDF/ChaCha20-Poly1305 control channel with frames up to
1024 plaintext bytes. They perform no socket or file operations.

`third_party/monocypher/` is Monocypher 4.0.2 at commit `0d85f98`, kept under
its own BSD-2-Clause or CC0 license in
[`LICENCE.md`](third_party/monocypher/LICENCE.md). The repository's license
applies to the original project code, not to the vendored Monocypher files.
All five vendored files match that upstream tag byte-for-byte. This historical
version predates the [4.0.3 timing-leak fix for EdDSA/Ed25519](https://github.com/LoupVaillant/Monocypher/releases/tag/4.0.3);
evaluate that update before any production use.
`aeabi.c` and `qnx_include/` support the freestanding QNX build.

```sh
OUT=/path/to/private-host-build sh tools/wcp-pair/build.sh host
WCP_CORE_HOST_LIB=/path/to/private-host-build/libwcp_core.dylib python3 tools/wcp-pair/test_wcp_core.py
OUT=/path/to/private-qnx-build sh tools/wcp-pair/build.sh qnx
```

The host build uses Homebrew OpenSSL 3. The test needs `srptools` and
`cryptography`, and checks the C core against an independent SRP client plus
the previously iPhone-validated Python counterparty in `tools/ap_pair.py`.

The QNX build writes unresolved symbol lists as `needs-*.txt` in `OUT`.
The historical offline comparison found these symbols in the unit's
`libcrypto.so.2` and the QNX libc. This build is a crypto core, not a loaded
MIB receiver library; no vehicle installation occurred in P0.
