# Apple IE laboratory comparison — selected, redacted observations

The laboratory AP and Mac capture were observed on 20 November 2026. A later iPhone observation used a private Golf-profile variant. This extract summarizes the contemporary test record; it is not a raw WLAN capture.

| Variant or check | Observed result |
| --- | --- |
| Laboratory AP with Apple IE | 504 of 506 inspected beacons carried OUI `00:a0:40` |
| Same laboratory AP without IE | 0 of 273 inspected beacons carried that OUI |
| iPhone present with private Golf-profile AP, no IE | Joined a previously saved network; WPA exchange and DHCP completed |
| iPhone present with matching Golf-profile AP, with IE | No paired iPhone run was performed |

The original beacon captures used the same Pi BSSID, channel, and network configuration between their IE variants. The private Golf-profile variant used identifiers and credentials that are excluded here. The iPhone association result measures saved-network autojoin. Wireless CarPlay intent and the IE's effect on that intent remained unmeasured in this Pi run.
