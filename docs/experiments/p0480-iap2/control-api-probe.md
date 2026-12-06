# CarPlay Control API probe

**Performed:** 19 November 2026, approximately 21:00–21:09 CET  
**Platform:** 2016 Golf 7 Variant, MIB2 Standard, `MST2_EU_VW_ZR_P0254T`  
**Place in sequence:** after the [manual hotspot and Bonjour observation](bonjour-observation.md), before Phase 2b  
**Result:** invitation endpoint returned `200 OK`; receiver callbacks depended on the observed path

The previous observation established hotspot reachability for the head-unit receiver and the iPhone's control TCP port. This probe tested the explicit CarPlay invitation using the iPhone and vehicle under the user's control.

## Setup and method

The P0480 iAP2 driver and `[WiFi]` configuration from Phase 2 remained installed. The Mac and iPhone used the Golf hotspot; the iPhone was connected by USB to the Mac during the probe. A private Mac runner, `carplay_ctrl_probe.py`, sent `GET /ctrl-int/1/connect` to the iPhone's current control endpoint. Its request carried the receiver device ID and AirPlay version headers. The runner observed subsequent connections to either the head unit or a temporary Mac test receiver for 40 seconds.

The probe compared four paths:

| Run | Receiver available to the iPhone |
| --- | --- |
| Car receiver | Existing MIB receiver in the Golf hotspot |
| Mac receiver over USB | Temporary Mac test receiver accessible through the USB path |
| Mac receiver with hotspot target | Temporary Mac receiver with a hotspot destination also available |
| Mac receiver, Wi-Fi only | Temporary Mac receiver announced and reachable only in the hotspot |

The head unit was observed through read-only AirPlay log checks. Its software configuration stayed at the Phase 2 state.

## Observations

- At the first check, the previously observed control endpoint was closed. A brief wired CarPlay connection to the Golf made the service appear again on a new port; the Mac saw its announcement over USB.
- All four invitations received `HTTP/1.1 200 OK`.
- The car-receiver run produced zero new MIB AirPlay log lines during the observation window.
- With the Mac receiver accessible over USB, the iPhone opened two connections. Each began with `POST /auth-setup RTSP/1.0` and a 33-byte body. The temporary receiver recorded the first request on each connection and stopped there.
- With a hotspot destination also available, the iPhone opened one receiver connection over USB and again began with `POST /auth-setup`.
- The Wi-Fi-only Mac receiver saw zero callback connections during its 40-second window.

The [redacted run summary](../../../evidence/p0480-iap2/control-api-probe-redacted.md) is derived from the private invitation, receiver, and MIB AirPlay-log captures. It preserves response statuses, callback counts, and the first request path.

## Interpretation

The `200 OK` response confirmed receipt of the control invitation; callback connections supplied the meaningful follow-through signal. In this setup, the iPhone followed the invitation to a USB-visible receiver and started with the existing MFi `/auth-setup` path. Its behavior over the Golf hotspot remained distinct: the callback count for the car receiver and the Wi-Fi-only Mac endpoint was zero during the recorded windows.

The historical probe runner was built for this Mac and vehicle. Its public release requires a review of device-specific access and identifiers. The published method, comparison table, and redacted evidence describe the completed experiment. Phase 2b subsequently tested an additional Bluetooth transport announcement.
