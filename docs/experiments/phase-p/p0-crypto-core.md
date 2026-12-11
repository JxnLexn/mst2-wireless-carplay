# Phase P0 — trace the receiver socket path and build the crypto core

- **Historical offline work:** 5 December 2026
- **Starting point:** [Phase P plan](pairing-library-plan.md)
- **Status at this point:** host and QNX builds checked offline; no MIB preload or vehicle run

Disassembly of the stock receiver showed that its HTTP server accepts connections through an imported libc `accept`, makes them nonblocking, and uses libdispatch read/write sources. The header path reaches libc `read` through the HTTP message parser; responses reach libc `writev`. Its media and event paths also use imported socket functions. This supported the original plan to intercept the control connection at the socket layer. It also exposed the buffering requirement: a wrapper would need to return complete decrypted plaintext to nonblocking reads and report already buffered plaintext as readable. This was static analysis of the shipping binaries, not a live hook test.

The [P0 C core](../../../tools/wcp-pair/README.md) implements transient SRP-6a, TLV8, HKDF, and framed ChaCha20-Poly1305 without socket or file operations. A host test passed **195/195** checks against `srptools` and the Python `ap_pair.py` counterparty, including twelve random sessions, matching SRP bytes, wrong proofs and malformed input, fragmented frames, both cipher directions, buffer limits, and tampering. The host test was repeated from the public source with synthetic data.

The QNX ARM build produced a shared object with the expected ELF flags and segments. Its only dynamic dependencies were `libcrypto.so.2` and `libc.so.3`; the unresolved symbols matched the expected big-number/randomness and basic libc helpers. This was a build result, not a load test of the core on QNX. The estimated SRP runtime remained unmeasured on the vehicle.

Monocypher 4.0.2 is vendored unchanged under its own dual license, with its notice in the source directory. The [upstream download page](https://monocypher.org/download/) notes a timing-leak issue in older versions; the historical 4.0.2 choice needs review before production deployment. P0 did not install or activate any library on the head unit.
