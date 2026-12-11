# Phase G2c — transient pairing succeeds over the Golf hotspot

- **Historical vehicle run:** 5 December 2026, same approved one-boot probe as G1/G2a
- **Starting point:** [G2a iOS diagnosis](g2a-ios-sysdiagnose.md) and [offline pairing counterparty](g-pairing-counterparty.md)

The Mac advertised `WCP-Golf` with the vehicle's device ID, pairing feature words, and `pi`/`pk`. Five seconds after advertising, it sent a control invitation to the iPhone's `_carplay-ctrl._tcp` service using the vehicle ID. The iPhone returned `200 OK`, immediately connected to the Mac test receiver over the Golf hotspot, and opened with `POST /pair-setup`.

The first request carried transient M1. The Mac counterparty answered M2; the iPhone returned M3 with a valid SRP client proof and received M4. This was an on-device confirmation of the previously community-derived **transient SRP-6a 3072/SHA-512 exchange using code `3939`**. The first encrypted control request decrypted successfully with the expected ChaCha20-Poly1305 framing: `POST /auth-setup`, CSeq 2, 33-byte body. The MIB's existing wired-CarPlay plug-in already implements that MFi-SAP endpoint. The Mac test receiver deliberately left this request unanswered, so the iPhone closed the connection after a wait. The [redacted event record](../../../evidence/phase-g/g2c-redacted.md) captures the milestones without payloads.

G2c established a working **iPhone-to-test-receiver** pairing and the next required request. It did not establish pairing inside the MIB receiver, the later AirPlay setup, media streams, or display output. The vehicle's own receiver library was unchanged during this Mac counterprobe.
