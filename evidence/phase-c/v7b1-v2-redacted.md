# V7b-1 V2 redacted event record

This is a paraphrase of private head-unit, iPhone, and I²C bridge logs from 23 November 2026. It omits Bluetooth addresses, configuration values, certificate and signature bytes, the certificate checksum, and raw challenge data.

| Sequence | Observed event |
| --- | --- |
| Bluetooth iAP2 | Link established; `0x1D00` received, `0x1D01` sent, `0x1D02` accepted, `0xAA00` received and acknowledged |
| Device access | `/dev/i2c99` opened; lock succeeded after 29 ms |
| Register step 1 | Send of register `0x00` returned `EIO` on 200 attempts, over roughly 2,506 ms |
| Bounded exit | Stop reason 1; total roughly 2,630 ms; unlock succeeded; no register read or challenge write |
| Repeated Bluetooth session | Identification and `0xAA00` repeated; no second device test in that adapter boot |
| USB control | `mm-ipod` read a 908-byte certificate and produced a 128-byte signature; iOS reported `0xAA05` |

The iPhone diagnostic recorded Bluetooth iAP2 `Connected`, identification `Accepted`, and accessory authentication `Unknown` through the observed window. The device test log contained only result codes, attempt counts, duration, and empty output lengths. It did not expose certificate or signature contents.
