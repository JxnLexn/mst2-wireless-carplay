# Research baseline — 19 November 2026

This page records the test vehicle's starting state on 19 November 2026.

## Test vehicle

| Item | Recorded starting state |
| --- | --- |
| Vehicle | 2016 Volkswagen Golf 7 Variant |
| Head unit | MIB2 Standard (MST2), part number `3Q0035846` |
| Software train | `MST2_EU_VW_ZR_P0254T` |
| MU version | `0254` |
| Existing CarPlay connection | Wired, over USB |
| Built-in wireless hardware | Wi-Fi hotspot and Bluetooth |

Scope: this vehicle and software version.

## Observed before Wireless CarPlay changes

- Wired CarPlay worked with an iPhone over USB.
- The head unit's built-in Wi-Fi hotspot worked; a Mac connected to it.

## Initial read-only inventory

A read-only inventory on 19 November 2026 identified QNX 6.5.0 on an i.MX6 Dual system. The installed P0254 CarPlay setup used a plug-in in `tsd.mibstd2.sal.main` and a USB iAP2 transport. Subsequent phases investigate the wireless radio, receiver integration, and session path.

## Evidence and scope

The model and software identifiers came from the head unit's version display. Wired CarPlay, hotspot connectivity, and the read-only inventory were checked on the test vehicle. Original firmware files, device-specific settings, credentials, and raw logs remain in private research storage.
