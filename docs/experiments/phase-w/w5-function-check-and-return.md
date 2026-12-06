# Phase W5 — function check and return to the original adapter

- **Performed:** 20 November 2026, following the approved WMM capture
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T
- **Result:** hotspot internet, Bluetooth hands-free, and wired CarPlay worked during the WMM boot; a button restart selected the original wireless adapter

[W2–W4](w2-w4-wmm-capture.md) measured WMM in AP frames and HT/QoS traffic from the iPhone. With the WMM copy still running, the user checked three ordinary functions: internet access through the Golf hotspot on the iPhone, Bluetooth hands-free, and wired CarPlay. Each worked in that observation. This check covered the functions named here; it was not a long-duration reliability or throughput test.

The head unit was then restarted with its power button. The one-boot selection had already been consumed. A subsequent read-only check found the wireless adapter running from its original executable path, no `armed` selection, and the inactive `cpu.conf` start gate still installed. WLAN and Telnet were available. The WMM copy remained staged but inactive. Interactive hands-free and wired-CarPlay checks after this return were not completed by the background checker, so their post-restart state is not recorded here.

The [redacted W5 sequence](../../../evidence/phase-w/w5-redacted.md) records the function checks and return state. It contains no device addresses, credentials, or raw logs. The public gate's offline host test independently confirms that a consumed `wmm` selection is followed by the stock executable on the next start. The historical vehicle return is the separate observation above.

## Phase W conclusion

The test demonstrated that enabling the AP's WMM advertisement allowed the iPhone to use 802.11n QoS uplink traffic on this P0254 setup. The Golf downlink stayed on legacy non-QoS framing and rejected Block Ack setup during W4. W5 found the listed user-visible functions operating during the WMM boot and confirmed the selected adapter reverted to the original on restart. The WMM hook's AP AIFS validation issue remained known.
