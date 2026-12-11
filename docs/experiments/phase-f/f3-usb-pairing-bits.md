# Phase F3 — iOS also chooses pairing over USB when the receiver advertises it

- **Historical Mac/iPhone test:** 5 December 2026
- **Starting point:** [P0 crypto core](../phase-p/p0-crypto-core.md)
- **Vehicle impact:** no head-unit file change; Mac test receiver only

The Mac advertised a test receiver with pairing feature bits and fresh `pi`/`pk`, then invited an iPhone over its USB connection. The iPhone returned `200 OK`, connected over USB, and sent `POST /pair-setup` as its first request. The transient M1–M4 exchange completed with a valid proof, and the first decrypted request was `POST /auth-setup` with a 33-byte body. No `/info` request preceded the pairing.

The earlier USB baseline without pairing features had begun with plaintext `/auth-setup`. F3 therefore showed that iOS chose the pairing path from the receiver advertisement in this test, regardless of the USB transport. A blanket feature change on the MIB would put wired CarPlay through the new pairing library as well. The historical design consequently favored advertising pairing on WLAN while preserving the original USB announcement until a complete receiver path had been tested. Interface-scoped advertising and changes to a late-created USB interface remained engineering questions.
