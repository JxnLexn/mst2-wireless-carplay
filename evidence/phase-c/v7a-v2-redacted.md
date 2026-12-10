# V7a V2 redacted event record

The table paraphrases synchronized private logs from the 23 November 2026 vehicle run. It preserves message order, types, lengths, and the observed acceptance while omitting Bluetooth addresses, device identifiers, configuration values, packet payloads, certificates, and challenge data. The head-unit clock was UTC and the iPhone log used local time; rows below are ordered by event rather than displaying device timestamps.

| Step | Head unit and radio observation | iPhone observation |
| --- | --- | --- |
| 1 | `iap2.cfg` read: 4,900 bytes, error 0; one overlong comment skipped; no required fields missing; generated `0x1D01` control message 214 bytes | Bluetooth iAP2 transport created |
| 2 | Outbound SPP connection; detection exchange; link SYN, SYN+ACK, and ACK | Link `Connected: 1`; control session version 2 |
| 3 | Received `StartIdentification` (`0x1D00`), then sent `IdentificationInformation` (`0x1D01`) as one 224-byte iAP2 packet in one `0x6200` transfer; module status 0 | Acknowledged the packet |
| 4 | Received `IdentificationAccepted` (`0x1D02`) in the same 25-byte HIF receive chunk as the ACK; parsed and acknowledged both | Identification state `Accepted`; three reported features: Device Notifications, Wi-Fi Info Sharing, BT Connection Status |
| 5 | Received and acknowledged `RequestAuthenticationCertificate` (`0xAA00`); sent no certificate | Accessory authentication started; state reported as `Unknown` in the observed window |

The private HCI capture showed the same RFCOMM message order and no subsequent iAP2 packet before the capture ended roughly 36 seconds after the final ACK. The approximately two-minute head-unit observation showed no subsequent V7a retry, reset, or session-end log. Neither capture establishes the eventual iOS authentication timeout. A later button restart returned the unit to its original adapter.
