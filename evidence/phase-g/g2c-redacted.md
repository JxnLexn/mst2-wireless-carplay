# G2c redacted event record

This is a paraphrased sequence from the private 5 December 2026 Mac and iPhone records. It omits device IDs, addresses, SRP values, shared keys, control-channel ciphertext, and the MFi-SAP body.

| Step | Observation |
| --- | --- |
| 1 | The Mac advertises a pairing-capable test receiver under the vehicle identity in the Golf hotspot. |
| 2 | Control invitation to the iPhone receives `200 OK`; iOS records a pending autoconnect. |
| 3 | iPhone connects over WLAN and sends `POST /pair-setup` M1 with transient flag `0x10`. |
| 4 | Counterparty returns M2; iPhone sends M3; client proof verifies; counterparty sends M4. |
| 5 | Encrypted control frame authenticates and decrypts to `POST /auth-setup` (CSeq 2, 33-byte body). |
| 6 | Test receiver does not answer `/auth-setup`; iPhone closes after the wait. |

The counterparty only observed the request after pairing. It did not complete MFi-SAP or start a CarPlay session.
