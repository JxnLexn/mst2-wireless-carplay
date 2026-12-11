# Phase V7b-2 — prepare Bluetooth MFi authentication

- **Historical preparation:** 4 December 2026
- **Starting point:** [V7b-1c corrected register reads](v7b1c-offline-preparation.md)
- **Status at this point:** built and verified offline; no V7b-2 vehicle run yet

V7b-1c was never exercised on the vehicle. V7b-2 incorporated its `SENDRECV` access form directly and added the protocol responses needed to test iPhone authentication in one boot.

On the first `RequestAuthenticationCertificate` (`0xAA00`), the probe waits until the request ACK has left its send path or a bounded delay expires. It then opens and locks the MFi device, reads the certificate, unlocks, and sends `AuthenticationCertificate` (`0xAA01`) only after a complete read. A 908-byte certificate yields a 928-byte iAP2 packet, split into 667-byte and 261-byte radio transfers. On `0xAA02`, the probe accepts only a 20-byte challenge after a certificate was sent. It passes that **fresh** challenge to the coprocessor, sends its returned signature as `0xAA03`, and records `0xAA04` or `0xAA05`. It never replays a captured USB response.

The probe limits certificate sends to one and signatures to two per session, with at most six chip jobs per adapter start. It logs message IDs, lengths, status codes, and counters while omitting certificate, challenge, and signature bytes. Device failures and incomplete sessions yield no authentication response.

The historical synthetic test passed **160/160** checks. The [public reconstruction and commands](../../../tools/README.md#phase-v7b-2-bluetooth-authentication-responses) also pass 160/160 using synthetic certificate and challenge data. A private P0254T build passed the structural verifier: one reused program header, four reviewed hooks, unchanged original bytes outside those sites, selected I²C commands, bounded register operations, and no embedded test certificate or signature. The public rebuilt executable differs from the historical vehicle copy and remains outside this repository.

Offline verification established packet construction and host-side sequencing. Whether the radio module accepted both transfers of the larger packet required the later vehicle test.
