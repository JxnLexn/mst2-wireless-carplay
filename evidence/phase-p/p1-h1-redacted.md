# P1 H1 redacted event record

This table paraphrases private Mac, MIB, and iPhone records from 5 December 2026. It omits network and device IDs, pairing keys, MFi-SAP payloads, plists, and stream contents.

| Step | Request and response | Observed implication |
| --- | --- | --- |
| 1 | USB iPhone to Mac: transient `/pair-setup` M1–M4 succeeds | Encrypted control channel established |
| 2 | `POST /auth-setup` (33-byte request) reaches the MIB in plaintext; `200 OK` (1076-byte response) returns through the encrypted channel | Stock receiver handles MFi-SAP over the relay |
| 3 | First SETUP binary plist (716 bytes) receives `200 OK` with event and timing ports | Initial session resources created; no stream keys in this first plist |
| 4 | `GET /info` receives `200 OK` (6371 bytes) | Stock feature bits, display, and audio capabilities returned |
| 5 | Event-port connection and timing UDP traffic occur; event payload bytes remain zero | Auxiliary channels open, with no event payload observed |
| 6 | `RECORD` receives `200 OK` | MIB reports the session started |
| 7 | iPhone sends `TEARDOWN`; MIB returns `200 OK` | Session ends immediately, before stream SETUP |

The MIB service stayed up and the vehicle did not restart in H1. The iPhone sysdiagnose was needed to identify why it sent TEARDOWN.
