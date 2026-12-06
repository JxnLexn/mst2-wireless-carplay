# Phase W2–W4 — WMM beacon and iPhone HT traffic

- **Performed:** 20 November 2026, approved one-boot WMM run and 29-second WLAN capture
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T, hotspot on 2.4 GHz channel 1
- **Result:** WMM appeared in AP management frames and the iPhone sent QoS data using 802.11n; the Golf's data frames to the iPhone remained non-QoS and non-HT

[W1](w1-inactive-wmm-install.md) staged the WMM copy without selecting it. After separate approval, W2 armed it for one boot. A button-triggered restart selected the WMM copy, consumed the selection, and brought the hotspot and Telnet back. The AP-start hook ran once.

## Values at the AP-start hook

Before the hook, the network service supplied `wmmEnabled=0` and `phy=0xe`. Its two EDCA sets were populated. The values below are `CWmin/CWmax/AIFS/TXOP` for BE, BK, VI, and VO:

| Access category | AP-owned set before hook | Station set before hook |
| --- | --- | --- |
| BE | `4/6/3/0` | `4/10/3/0` |
| BK | `4/10/7/0` | `4/10/7/0` |
| VI | `3/4/1/94` | `3/4/2/94` |
| VO | `2/3/1/47` | `2/3/2/47` |

The hook set `wmmEnabled=1`. Its historical validity check required AIFS at least 2 for every entry, including the AP-owned set. VI and VO in that set had valid AP AIFS values of 1, so the hook replaced **all eight entries** with the station defaults. The emitted WMM parameters therefore matched the station column. This is a known limitation of the [historical WMM source](../../../tools/wcp-bt/wcp_wmm.c), preserved in the public reconstruction. It made AP-owned video and voice contention less aggressive than the supplied values.

## W4 radio capture

The 29-second capture showed the WMM parameter element in beacons, probe responses, and the association response. Its vendor OUI was `00:50:f2`, type 2, subtype 1, version 1. The iPhone's association request contained HT Capabilities and a WMM information element. WPA2 association completed. The HT protection mode in the AP's HT Operation element was 0 after the association; the earlier non-HT capture had shown mode 3.

For **iPhone → Golf**, the capture contained 106 QoS data frames using HT MCS 5–7, about 52–65 Mbit/s at the recorded PHY rates, plus 218 QoS Null power-save frames. For **Golf → iPhone**, it contained 47 unicast data frames, all without QoS or HT, at legacy rates from 1 to 48 Mbit/s, most often 12 Mbit/s. The Golf rejected the iPhone's repeated Block Ack setup requests with status 37. The capture also contained 62 Golf broadcast or multicast frames. A macOS system-information observation during W2/W3 showed the Mac connected at 802.11n MCS 7, 65 Mbit/s; it lacked a matching Mac baseline on the original adapter.

The WMM element was present in the AP's management frames. The Apple Device Information Element was absent in the captured beacons and probe responses. The [redacted measurement extract](../../../evidence/phase-w/w2-w4-redacted.md) gives the bounded counts and frame types without MAC addresses, SSID, raw payloads, or a packet capture.

## Interpretation

The WMM switch changed what the AP advertised, and the iPhone then used HT/QoS for its transmissions. The AP's own data transmissions still used legacy framing in this observation, and Block Ack setup remained rejected. The reason for that directional difference was unresolved. W5 checked the ordinary user-visible functions while this WMM copy was running, then the unit was restarted to select the original adapter.
