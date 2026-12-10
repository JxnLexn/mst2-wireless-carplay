# From Phase W to D — Apple IE evidence and the Pi test boundary

- **Period:** 19–20 November 2026
- **Question:** which part of the Golf's wireless path should be investigated after the WMM result?

[Phase W](../phase-w/w5-function-check-and-return.md) showed that a host-side switch made the UGZZF module advertise WMM. The iPhone then sent 802.11n QoS traffic to the Golf. The Golf's transmitted data frames stayed on legacy non-QoS rates, and it rejected Block Ack setup requests. Offline inspection placed the remaining AP frame construction and transmit decisions inside the module firmware.

Earlier WLAN captures also showed an Apple Device Information Element with OUI `00:a0:40` in a working wireless CarPlay adapter's beacon. The Golf's captured beacons lacked that element. This was an observed difference between two devices; the captures did not establish that the element caused the iPhone's different CarPlay behavior.

## Raspberry Pi laboratory comparison

A Raspberry Pi AP was prepared with the same configuration in two variants, distinguished by `hostapd`'s `vendor_elements`. A Mac capture verified that the IE variant actually transmitted the 69-byte Apple element: 504 of 506 inspected beacons carried the OUI. The variant without IE had 0 of 273 beacons carrying it. These were AP transmission checks, performed without an iPhone present.

A later Pi variant reproduced the Golf network profile privately. When the iPhone was present, it joined the **no-IE** variant and completed ordinary WPA and DHCP setup. At that time the network was already saved on the iPhone. The iPhone was not tested against the matching **with-IE** variant. The observed association therefore established normal Wi-Fi autojoin for a saved network; it left the CarPlay start condition unresolved. [The redacted Pi extract](../../../evidence/phase-d/pi-apple-ie-redacted.md) records the variants without SSID, passphrase, BSSID, or phone identifiers.

The next step in the historical investigation was to examine the UGZZF firmware itself. Offline disassembly identified an `adf0` read command and expected Flash/RAM windows. Phase D then tested that read path on the vehicle with a bounded list of five known addresses. This transition records the reason for the read test; it makes no claim that the Pi experiment measured an iPhone response to the Apple IE.
