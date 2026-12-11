# Phase G — prepare a transient pairing counterparty

- **Historical preparation:** 5 December 2026
- **Starting point:** [same-identity receiver counterprobe](g-counterprobe-plan.md)
- **Status at this point:** implemented and tested offline; no iPhone pairing run yet

The V7c-1 Mac counterprobe had received `POST /pair-setup` as the first wireless receiver request. The next offline step built a counterparty for the M1–M4 transient pairing exchange. It uses SRP-6a with a 3072-bit group, SHA-512, and the community-described transient code `3939`. After a successful client proof, it derives the control-channel keys with HKDF-SHA512 and decrypts framed ChaCha20-Poly1305 requests. It reports each decrypted request without answering the subsequent CarPlay protocol.

The [public implementation and tests](../../../tools/README.md#phase-g-transient-pairing-counterparty) use `cryptography`; the test adds `srptools` as an independent SRP client. Twelve complete randomized exchanges, encrypted frames, a wrong-code rejection, and a local TCP/socket end-to-end path passed **83/83** checks. These were synthetic offline checks. The code and framing assumptions came from community receiver behavior and the observed M1 request; their compatibility with this iPhone remained to be tested in G2a/G2c.

The historical Mac receiver gained an `--answer` option to invoke this counterparty and save full received requests privately. The public module contains no captured iPhone payloads, private keys, or device-specific identifiers.
