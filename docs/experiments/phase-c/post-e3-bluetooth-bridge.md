# After E3 — finding the Bluetooth iAP path

- **Investigated:** 21 November 2026, offline after the E3 vehicle run
- **Question:** can the Golf initiate an SPP connection to the iPhone's iAP service?

E3 established that the Apple information element reached the air. During the observed E3 window, the iPhone did not initiate a wireless CarPlay session. The next investigation therefore focused on the Bluetooth iAP path left open by C2 v3.

A read-only SDP query from a Mac listed the iPhone's **Wireless iAP** and **Wireless iAP v2** services on RFCOMM channel 1. The query triggered a pairing request on the iPhone; the request was canceled. The iPhone service UUID ending in `…cafe` and the accessory UUID ending in `…caff` describe different roles. Earlier Golf logs already reported the remote service as SPP (`service=0x1`, `version=0x102`, `ext_info=0x01`). Interpreting `ext_info=0x01` as channel 1 remained a hypothesis.

In the earlier C-series vehicle logs, the Golf initiated hands-free, phonebook, and message-profile connections. The observed SPP connections were initiated by the iPhone during USB CarPlay. Offline analysis found the WA's existing `DeviceManager::ConnectDevice` path, which could request `function=0x1` for the paired phone. That gave V4 a bounded way to test an outgoing request without changing the Golf's published SPP UUID.

The first E3 AP-template message had been rejected by the volatile pre-handler's format check; later transmitted frames carried the IE. The exact reason for that first rejection was unresolved and did not alter the Bluetooth question. [Selected findings](../../../evidence/phase-c/post-e3-redacted.md) omit device identifiers and raw SDP output.
