# Phase V7b-1 — prepare a bounded MFi device probe

- **Historical preparation:** 23 November 2026
- **Starting point:** [V7a accepted Bluetooth identification](v7a-v2-identification-result.md)
- **Status at this point:** built and checked offline; no V7b-1 vehicle run yet

V7a stopped when the iPhone requested the MFi authentication certificate (`0xAA00`). V7b-1 asked a narrower question: can the wireless-adapter process access the head unit's existing authentication device while no USB iPhone is attached? This probe does not send a certificate or signature over Bluetooth.

## Proposed device transaction

The probe waits at least 500 ms after `0xAA00`, outside the receive callback, then runs once per adapter start. It opens `/dev/i2c99`, acquires the driver's lock, and executes a nine-step register sequence: version, certificate length, paged certificate, device information, a fixed public 20-byte test challenge, signature start, status, signature length, and signature. It unlocks and closes on completion or failure. Each transfer has at most 200 attempts with a 5 ms pause, and the whole transaction has a 3 s budget.

The certificate and signature stay in process memory. The log records return codes, attempts, duration, the four version bytes, lengths, status, and a checksum of the certificate. The historical checksum comparison was private. The public source contains only a synthetic test challenge and no certificate, signature, device identifier, or Wi-Fi credential.

## Offline verification

The historical probe passed 136/136 synthetic host checks and the structural patch check. The reconstructed [public source and reproduction commands](../../../tools/README.md#phase-v7b-1-bounded-mfi-device-probe) also pass 136/136 checks. A private P0254T build passed the public structural verifier: one reused program header, QNX note preserved, 29 original bytes changed only at the header and four hooks, selected P0254 imports, the nine-step register table, bounded device commands, and no Bluetooth certificate response. The one-boot gate's host test passed; `make_install.py` prepared an inactive file set from private inputs.

The generated public-reconstruction binary differs from the historical vehicle artifact. No OEM executable, certificate, or raw device log is stored here. The remaining question for V2 was whether the coprocessor would answer this access pattern on the vehicle.
