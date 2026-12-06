# P0480 iAP2 evaluation — Phase 2: Wi-Fi configuration

**Initial run:** 19 November 2026, approximately 19:20–19:27 CET; iPhone Bluetooth off  
**Repeat:** 19 November 2026, approximately 19:31–19:39 CET; iPhone Bluetooth on  
**Platform:** 2016 Golf 7 Variant, MIB2 Standard, `MST2_EU_VW_ZR_P0254T`  
**Result:** iAP2 Wi-Fi configuration exchange confirmed

[Phase 1](phase-1.md) established wired CarPlay compatibility with the P0480 iAP2 driver. Phase 2 added a `[WiFi]` section to `iap2.cfg` and observed how the iPhone responded over the existing USB connection.

## Question

Would iOS accept an advertised Wi-Fi CarPlay transport, request the hotspot settings, and report wireless CarPlay availability?

## Method

The P0480 driver from Phase 1 remained installed. The original `iap2.cfg` backup from Phase 1 was checked. The installed configuration was then extended with a `[WiFi]` section for this vehicle's hotspot, read back, and verified. The test recorded the decoded iAP2 session and observed the `wlan0` client table after the iPhone was unplugged. A second USB session repeated the protocol check with iPhone Bluetooth enabled.

The original vehicle runner was `mib_phase2.py` (`install` for the first run, `check` for the repeat). [Tooling and reproducibility](../../../tools/README.md) records its role and the public log-analysis tool.

## Observations

| Observation | Phase 1: original configuration | Phase 2: `[WiFi]` configuration |
| --- | --- | --- |
| Advertised transport | USB component with `TransportSupportsCarPlay` | USB component plus `WiFiTransportComponent` with `TransportSupportsCarPlay` |
| iOS identification | `IdentificationAccepted` | `IdentificationAccepted` in both Phase 2 runs |
| Authentication | `AuthenticationSucceeded` | `AuthenticationSucceeded` in both Phase 2 runs |
| Wi-Fi exchange | USB compatibility reference | iOS sent `5702`; the driver answered with `5703`, including hotspot settings |
| Availability | Phase 1 reference | iOS sent `4E0D` with status `01`; PPS reported `DeviceWirelessCarPlayStatus::Available` |

The `5703` response contained WPA2 settings and channel 1. The iPhone displayed an option related to wireless CarPlay. With Bluetooth off, it prompted the user to enable Bluetooth for wireless use. Wired CarPlay continued to operate during both runs.

After the initial USB disconnection, the three-minute observation recorded **zero new iPhone entries on `wlan0`**. The Bluetooth-on repeat used a shorter post-disconnection check; its later ARP reading likewise recorded zero iPhone entries. A later manual hotspot experiment belongs to a separate observation.

## Evidence

The [selected, redacted iAP2 excerpt](../../../evidence/p0480-iap2/phase-2-redacted.log) shows the event sequence in both runs. Its SSID and passphrase fields contain placeholders. The full logs, configuration, OEM driver, and device-specific values remain in private research storage.

The public [read-only capture tool and iAP2 log summarizer](../../../tools/README.md) support local acquisition and event-label analysis on a compatible unit. They were created after these vehicle tests; the original runs used the private phase runner. The capture tool has been tested offline with a simulated FTP client.

## Outcome and handoff

The iAP2 portion of the Wi-Fi-transport hypothesis was confirmed in two runs: iOS accepted the transport, requested its configuration, and reported availability. The automatic transition from USB to the Golf hotspot remained the next question. Phase 2b subsequently tested a Bluetooth transport announcement.
