# Research baseline — 19 November 2026

This page records observations from the test vehicle at the start of the Wireless CarPlay research. The date above is when the starting state was recorded, not the date this page was published.

## Test vehicle

| Item | Recorded starting state |
| --- | --- |
| Vehicle | 2016 Volkswagen Golf 7 Variant |
| Head unit | MIB2 Standard (MST2), part number `3Q0035846` |
| Software train | `MST2_EU_VW_ZR_P0254T` |
| MU version | `0254` |
| Existing CarPlay connection | Wired, over USB |
| Built-in wireless hardware | Wi-Fi hotspot and Bluetooth |

These identifiers describe one vehicle and software version. They do not establish compatibility with other MIB2 units.

## Observed before Wireless CarPlay changes

- Wired CarPlay worked with an iPhone over USB.
- The head unit's built-in Wi-Fi hotspot worked; a Mac connected to it.
- The initial inventory found no installed `mib-std2-wirelessbridge` modification. That separate project targets experimental wireless Android Auto and served as a research reference.
- At this point, this project had not demonstrated an integrated Wireless CarPlay session on the head unit.

## Initial read-only inventory

A read-only inventory on 19 November 2026 identified QNX 6.5.0 on an i.MX6 Dual system. The installed P0254 CarPlay setup used a plug-in in `tsd.mibstd2.sal.main` and an iAP2 transport for USB. No installed Bluetooth or Wi-Fi iAP2 transport was identified in that inventory.

Those observations described the software present at the starting point. They did **not** show whether the built-in radio, the existing receiver, or a later software extension could support a complete wireless session.

## Evidence and limits

The model and software identifiers came from the head unit's version display. Wired CarPlay, hotspot connectivity, and the read-only inventory were checked on the test vehicle. Original firmware files, device-specific settings, credentials, and raw logs are retained privately and are not distributed here.

Subsequent findings and experiments belong to their original phase or test identifiers. Their results must not be read back into this baseline.
