# Phase W2–W4 — selected, redacted measurements

This extract comes from the contemporaneous Phase C test plan and the private 29-second WLAN capture summary from 20 November 2026. It is not a verbatim packet capture or device log. SSID, MAC addresses, device identifiers, Wi-Fi credentials, payloads, and capture file are omitted.

## W2/W3 boot and hook

| Step | Observed value |
| --- | --- |
| One-boot selection | `wmm` selected and consumed |
| Wireless adapter process | WMM copy for that boot |
| AP-start hook | One call |
| Before hook | `wmmEnabled=0`, `phy=0xe`; both EDCA sets populated |
| After hook | `wmmEnabled=1`; all eight EDCA entries replaced because historical check rejected AP-owned AIFS 1 |
| Basic operation | Hotspot and Telnet returned |

## W4 management and data frames

| Direction or frame | Selected observation |
| --- | --- |
| Beacon, probe response, association response | WMM parameter element, OUI `00:50:f2`, type 2, subtype 1 |
| iPhone association request | HT Capabilities and WMM information element |
| iPhone → Golf | 106 QoS HT data frames, MCS 5–7; 218 QoS Null frames |
| Golf → iPhone | 47 unicast data frames, all non-QoS and non-HT, mostly 12 Mbit/s; 62 broadcast/multicast frames |
| Block Ack setup | Repeated iPhone ADDBA requests rejected by Golf with status 37 |
| Apple Device Information Element | Absent from captured beacons and probe responses |

The counts apply to this 29-second capture on 2.4 GHz channel 1. They describe the observed direction-specific WLAN behavior, not an end-to-end CarPlay throughput test.
