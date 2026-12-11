# V7c-1 V2 redacted event record

This table paraphrases private records from 5 December 2026. It preserves message order, types, lengths, and visible outcomes. It omits Bluetooth addresses, Wi-Fi credentials, iPhone identifiers, receiver identifiers, packet payloads, and certificate material.

| Step | Head unit, radio, or Mac observation | iPhone observation |
| --- | --- | --- |
| 1 | Bluetooth iAP2 link and MFi authentication completed as in V7b-2a | `AuthenticationSucceeded` (`0xAA05`) |
| 2 | Probe sent `0x4E01` and `0x4E03`; answered `0x5702` with a 55-byte `0x5703` | Reported `0x4E0D` value 1 and `0x4E0E` with parameter lengths 22 and 29 bytes |
| 3 | Probe answered `0x4E0E` and a second `0x5702` with `0x5703`; all subsequent sends confirmed; no status-7 rejection | Joined the Golf hotspot automatically; it appeared as a CarPlay network |
| 4 | Hotspot advertised the stock `CarPlay._airplay._tcp` receiver | Advertised `_carplay-ctrl._tcp` and searched for the receiver with Bonjour |
| 5 | Invitation to the stock MIB receiver received `200 OK`; no new AirPlay session line in the observed log | No completed stock-receiver session observed |
| 6 | Separate Mac test receiver advertised pairing features and received a connection | First request: `POST /pair-setup` with TLV8 M1 and transient flag |

The Mac counterprobe was a separate network receiver in the existing hotspot. The table does not infer a complete stock-receiver packet trace from the Mac station's limited view of WPA2 unicast traffic.
