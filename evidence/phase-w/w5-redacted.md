# Phase W5 — selected, redacted function and return sequence

This extract is based on the contemporaneous Phase C test plan for 20 November 2026. It is not a verbatim device log. Device addresses, SSID, credentials, payloads, and raw service output are omitted.

| Stage | Observed result |
| --- | --- |
| WMM copy running | iPhone hotspot internet worked |
| WMM copy running | Bluetooth hands-free worked |
| WMM copy running | Wired CarPlay worked |
| Button-triggered restart | Wireless adapter ran from the original path |
| Read-only post-restart check | `armed` absent; inactive `cpu.conf` gate remained; WLAN and Telnet available |
| Additional post-restart checks | Hands-free and wired CarPlay were not separately completed by the background checker |

The checks establish the listed behavior in this run. Extended stability, bidirectional 802.11n operation, and an end-to-end wireless CarPlay session remained outside its scope.
