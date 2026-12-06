# P0480 iAP2 evaluation — Phase 2b: Bluetooth transport announcement

**Performed:** 19 November 2026, approximately 21:14–21:20 CET  
**Platform:** 2016 Golf 7 Variant, MIB2 Standard, `MST2_EU_VW_ZR_P0254T`  
**Result:** Bluetooth transport advertisement accepted in the USB iAP2 session

[Phase 2](phase-2.md) established the Wi-Fi configuration exchange over USB. The intervening [Bonjour observation](bonjour-observation.md) and [Control API probe](control-api-probe.md) showed network reachability and a path-dependent receiver callback. Phase 2b then added a Bluetooth transport announcement to the same iAP2 configuration.

## Question

How would iOS respond if the head unit identified both its Bluetooth and Wi-Fi transports during the wired iAP2 session?

## Method

The P0480 driver and `[WiFi]` configuration remained installed. The private `mib_phase2b.py` runner added a `[bluetooth]` section to `iap2.cfg` using the head unit's own Bluetooth address. Before the change, the runner checked that address against the CarPlay receiver's device ID. It read the resulting configuration back and verified its SHA-256 value.

The test then connected the iPhone by USB, observed wired CarPlay, and captured the decoded iAP2, PPS, and head-unit logs. The original runner included a rollback path to the Phase 2 configuration. Its role is listed in the [tooling notes](../../../tools/README.md).

## Observations

| Observation | Phase 2: Wi-Fi configuration | Phase 2b: Wi-Fi and Bluetooth configuration |
| --- | --- | --- |
| USB iAP2 identification | USB and `WiFiTransportComponent` | USB, `BluetoothTransportComponent`, and `WiFiTransportComponent` |
| iOS response | `IdentificationAccepted`, `AuthenticationSucceeded` | The same accepted identification and successful authentication |
| Bluetooth messages | Phase 2 reference | `4E01` component information, `4E03` start request, and ten `4E04` connection updates in the captured log |
| Wi-Fi exchange and status | `5702`/`5703`, then `4E0D Available` | The same exchange and availability status |

The `BluetoothTransportComponent` included the head unit's Bluetooth address. The `4E04` updates described connected phone profiles. Wired CarPlay continued to operate in the vehicle test.

The head-unit log recorded the iPhone leaving the hotspot about 17 seconds before the wired CarPlay session began. After unplugging, the system recorded the USB session ending; the following WLAN observation lasted only a few seconds and recorded zero wireless CarPlay session starts. The user also reported that a manual attempt to rejoin the Golf hotspot produced no connection and did not retain the network.

## Evidence and interpretation

The [selected, redacted iAP2 excerpt](../../../evidence/p0480-iap2/phase-2b-redacted.log) preserves the transport and message sequence. Bluetooth address, Wi-Fi credentials, device-specific payloads, and full logs remain in private research storage. The public [log summarizer](../../../tools/iap2_log_summary.py) now recognizes the Bluetooth transport and `4E01`/`4E03`/`4E04` events; it was added after the vehicle test.

Phase 2b measured **Bluetooth transport advertisement inside a USB iAP2 session**. A separate iAP2 link over Bluetooth remained a future milestone. One hypothesis was that iOS had begun treating the Golf hotspot as a vehicle CarPlay network and expected a Bluetooth-side session start; the short post-unplug observation and the manual-join report leave that explanation open.

At the end of Phase 2b, the P0480 driver and configuration with `[WiFi]` and `[bluetooth]` remained installed. This describes the historical end-of-phase state.
