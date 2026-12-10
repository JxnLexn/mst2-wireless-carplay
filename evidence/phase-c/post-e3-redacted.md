# Post-E3 Bluetooth bridge — selected findings

This is a redacted summary of the 21 November 2026 offline analysis, not a raw SDP transcript or service log.

| Source | Finding | Limit |
| --- | --- | --- |
| iPhone SDP query | Wireless iAP and Wireless iAP v2 were advertised on RFCOMM channel 1 | Pairing was canceled; no RFCOMM payload exchange occurred |
| Earlier Golf logs | Remote SPP service appeared with `version=0x102`, `ext_info=0x01` | The meaning of `ext_info` was not independently confirmed |
| Earlier C2 logs | The iPhone had initiated SPP during USB CarPlay | Its iAP payload behavior remained unknown |
| WA static analysis | `DeviceManager::ConnectDevice` supports an outgoing SPP request | Whether the module would complete it was untested |

Device addresses, full SDP records, and private logs are excluded.
