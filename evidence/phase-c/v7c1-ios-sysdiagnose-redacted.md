# V7c-1 iOS sysdiagnose redacted timeline

This table paraphrases private iPhone logs from the 5 December 2026 run. It preserves relative order and diagnostic result codes. It omits the phone, vehicle, and receiver identifiers, network credentials, and raw log lines.

| Relative step | iOS observation |
| --- | --- |
| 1 | CarKit accepts the Bluetooth accessory after MFi certificate verification and finds an existing wired-CarPlay pairing record. |
| 2 | iOS receives Wi-Fi credentials, records channel 1 and security type 2, saves the hotspot as a CarPlay network, and starts a wireless reconnect with a session-start deadline. |
| 3 | AirPlay sees the hotspot as `IsCarPlay: Y`, starts `_carplay-ctrl._tcp`, and browses `_airplay._tcp` for the vehicle receiver. |
| 4 | AirPlay finds the stock receiver but rejects its endpoint description with `kAPEndpointDescriptionError_Unsupported` (`-71754`). |
| 5 | The wireless attempt times out in discovery phase 1; CarKit ends that attempt. |
| 6 | A later control invitation arrives, but AirPlay reports no matching endpoint for that device ID. |

The observed session-start window was approximately 30 seconds after joining the hotspot. The log did not identify which receiver attribute caused `Unsupported`.
