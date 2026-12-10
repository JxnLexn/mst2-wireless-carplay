# Phase E3c–E3d — Apple IE on air and return to stock

- **Performed:** 21 November 2026, after [E3a–E3b staging](e3a-e3b-staging.md)
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T, UGZZF `X101A_D408`
- **Result:** the volatile pre-handler reached the AP template path and put the Apple IE into transmitted frames; the IE alone did not start wireless CarPlay

After separate approval, the user selected `adfe` for one boot and restarted the MIB with its power button. The selection was consumed. Preparation began with the first HIF message after WA registration. The dispatcher and router table matched the image, all 168 code words were written with status zero, and readback matched the code and saved trailing bytes. The probe reported ready roughly three seconds after WA start, about six seconds before AP start.

At AP start, the third hook queued the one-word entry change before `0xa503`. The module confirmed `0x1c1243f0 := 0x3c126000` with status zero; the AP-start reply followed about four seconds later. The first live check saw 19 pre-handler calls, one `0x0318` template message, zero extended frames, and one rejected frame. At 60 seconds, the counters were 41 calls, two template messages, two extended frames, and one rejected frame. The 300-second check showed 109 calls, four template messages, six extended frames, and one rejected frame. The table and code matched their expectations at those checks. The first template was rejected by the pre-handler's format checks; the later transmitted templates were extended. The precise reason for the first rejection was not established in E3.

## Passive radio observation

A Mac monitor capture on channel 1 observed 274 beacons and 111 probe responses from the target BSSID. A strict aggregate recheck of the retained private capture parses the Apple `00:a0:40` type-0 IE in **274/274 beacons** and **110/111 probe responses**; the remaining probe response is truncated in the capture. In every complete matching frame, the Apple IE is the last parsed element. The contemporaneous report grouped the 385 target frames as IE-bearing and also noted damaged frames. The stricter counts are preserved in the [redacted evidence](../../../evidence/phase-e/e3-vehicle-redacted.md). No raw capture, BSSID, SSID, or device-specific IE fields are published.

The hotspot stayed available. The user checked Bluetooth hands-free and wired CarPlay during this boot; both worked. That confirms the tested functions during the E3 run, not every function of the head unit.

## iPhone observation and limit

For about six minutes with USB disconnected and Bluetooth connected to the Golf, the iPhone did not show the Golf as a new wireless CarPlay candidate. The hotspot appeared as a normal secured network. The user joined it manually because it had been forgotten during the earlier Pi test. The iPhone's network details offered a CarPlay management link, but that association may have come from the earlier USB/iAP2 configuration; its timing was not established here. The iPhone sent ordinary mDNS traffic, while the observation saw no `_airplay._tcp` query, no `_carplay-ctrl._tcp` announcement, and no new connection to the MIB AirPlay receiver. Pressing the voice button invoked VW voice control.

E3 therefore demonstrated that the **radio-side IE mechanism worked** on the tested unit. It did not establish that the IE is sufficient for iOS to initiate wireless CarPlay, nor whether it remains necessary when a Bluetooth-iAP2 start path exists. The manual hotspot join also prevents attributing the different Wi-Fi behavior relative to Phase 2b solely to the IE.

For E3d, the user performed a long-press MIB restart after the 300-second check, because the radio and iPhone observations were already complete. The scheduled 900-, 1,800-, and 3,600-second checks did **not** run on the vehicle, and the probe produced no normal end line. The following status showed the original wireless adapter running from its stock path, no armed selection, and the staged E3 copy inactive. The O8 module-reset evidence supports restoration of the Flash-backed router table on that restart; E3d did not separately read the table after reboot.
