# Manual hotspot and Bonjour observation

**Performed:** 19 November 2026, approximately 19:43–19:47 CET  
**Platform:** 2016 Golf 7 Variant, MIB2 Standard, `MST2_EU_VW_ZR_P0254T`  
**Place in sequence:** after [P0480 iAP2 Phase 2](phase-2.md), before the CarPlay Control API probe

This observation examined network reachability after the iPhone joined the Golf hotspot manually. The P0480 driver and `[WiFi]` configuration from Phase 2 remained installed.

## Setup and method

The iPhone was connected to the Mac by USB, had Bluetooth enabled, and manually joined the Golf hotspot over Wi-Fi. The Mac used `dns-sd` to browse Bonjour services on its available interfaces. A read-only helper collected `arp -an` from the head unit every 15 seconds. The observation also included a direct TCP reachability check to the iPhone's then-current CarPlay control port.

The head unit's configuration stayed at its Phase 2 state during this observation.

## Observations

- A new, persistent `wlan0` ARP entry appeared at 19:44:32 after the manual iPhone connection. The [redacted ARP timeline](../../../evidence/p0480-iap2/bonjour-arp-redacted.md) assigns it the stable alias `client-3`.
- On the Golf hotspot, the Mac discovered the head unit's `CarPlay._airplay._tcp` receiver on TCP port 5000. The observed TXT record reported `model=VW3700`, `srcvers=210.81`, and `features=0x444C0B80,0x1`.
- The iPhone's `_carplay-ctrl._tcp` announcement appeared to the Mac over the iPhone's USB connection. A direct mDNS query to the iPhone's hotspot address returned `_apple-mobdev2`, `_remotepairing`, and `_asquic`.
- A direct TCP check reached the iPhone's observed CarPlay control port through the hotspot.

| Path | Observed service information |
| --- | --- |
| Golf hotspot → head unit | `CarPlay._airplay._tcp` receiver advertised |
| iPhone USB → Mac | `_carplay-ctrl._tcp` advertised |
| Golf hotspot → iPhone | Other Bonjour services discovered; CarPlay control TCP port reachable |

## Evidence and interpretation

The [ARP timeline](../../../evidence/p0480-iap2/bonjour-arp-redacted.md) is derived from 16 private command outputs with stable aliases in place of addresses. The Bonjour and TCP findings were recorded in contemporaneous private lab notes.

Manual Wi-Fi association provided network reachability between the iPhone and the head unit. The service-discovery paths differed between USB and the Golf hotspot. The subsequent CarPlay Control API probe tested whether an explicit invitation could start a session over these paths.

## Repeating the observation

On a compatible unit, connect the iPhone to the Mac by USB, join the head unit's hotspot manually, and inspect Bonjour browsing on both the USB and Wi-Fi interfaces. The Mac's `dns-sd -B _airplay._tcp` and `dns-sd -B _carplay-ctrl._tcp` commands show service instances and interface indexes. Repeated read-only `arp -an` snapshots on the head unit show when a hotspot client appears. Keep original captures in private storage and replace device addresses before sharing excerpts.
