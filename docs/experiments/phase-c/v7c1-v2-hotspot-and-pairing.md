# Phase V7c-1 V2 — the iPhone joins the hotspot as a CarPlay network

- **Historical vehicle run:** 5 December 2026, one approved probe boot
- **Starting point:** [V0–V1 inactive staging](v7c1-v0-v1-staging.md)

With USB unplugged, V7c-1 repeated the successful Bluetooth link, identification, and MFi authentication from V7b-2a. After `AuthenticationSucceeded` (`0xAA05`), it sent `0x4E01` and `0x4E03`. It answered the iPhone's first `0x5702` with Wi-Fi configuration (`0x5703`, 55 bytes). The iPhone then sent `DeviceWirelessCarPlayStatus` (`0x4E0D`, value 1) and a newly observed `DeviceTransportIdentifierNotification` (`0x4E0E`). The probe answered that and a second `0x5702` with `0x5703`. All five subsequent probe sends were confirmed, with no module rejection. Credentials were absent from the log. The [redacted event record](../../../evidence/phase-c/v7c1-v2-redacted.md) preserves the sequence.

The iPhone **left another WLAN and joined the Golf hotspot on its own** while connected by Bluetooth. Its Wi-Fi list showed the hotspot with a CarPlay symbol. In that hotspot it advertised `_carplay-ctrl._tcp` and searched for `_airplay._tcp`; its mDNS known-answer list included the MIB receiver. The Apple information element was not active in this boot, so this run showed it was unnecessary for this iPhone's hotspot join.

The session with the stock MIB receiver did not start. A control invitation to the MIB receiver received `200 OK`, but the observed head-unit log showed no new AirPlay session line. A Mac station in the same WPA2 network could not inspect all unicast traffic between the iPhone and MIB, so this was an incomplete negative observation.

A same-boot counterprobe advertised a separate Mac test receiver with pairing features and invited the iPhone over the Golf hotspot. The iPhone accepted the invitation, connected over WLAN, and opened with `POST /pair-setup` (TLV8 M1, transient flag). This was the first observed receiver request over the wireless CarPlay network. It made receiver pairing support the leading explanation for the stock receiver's failure to progress. The later iOS sysdiagnose narrowed that explanation further. The vehicle's own receiver and firmware were unchanged by the Mac counterprobe.
