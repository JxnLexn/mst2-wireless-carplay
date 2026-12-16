# 13 December: from R2 to automatic Wi-Fi recovery

**Performed:** separate vehicle and offline checks on 13 December 2026. **Platform:** the tested Golf 7 Variant with P0254T. R2 and R3 were different revisions; the observations below do not describe one continuous run.

## The gap in R2

After a normal R2 start, Wireless CarPlay, music and a USB transition worked. Unplugging USB led to a new invitation and a wireless session. In the same vehicle test, switching the iPhone's Wi-Fi off and back on ended the wireless session without an observed new invitation for roughly 83 seconds. The record did not establish whether the iPhone had rejoined the hotspot throughout that interval.

An earlier start also reached `GET /info` but ended about 10.5 seconds later without an accepted event channel or `RECORD`. The receiver reported connection error −6753. A later successful start did not reproduce that failure, so its cause remained open.

The R2 diagnosis separated an accepted HTTP invitation from an actual CarPlay session. Its bounded retries covered transport errors and a narrowly defined setup timeout. An ordinary session end without a recognized transport error fell between those cases.

## R3's recovery path

R3 added a check after a previously established wireless session ends. It resolves the known iPhone control service again, waits for evidence that the endpoint has become unavailable, and invites it when it returns. A fresh Bonjour announcement can advance the attempt; USB and an active session take precedence. The same invitation is not sent continuously after it has left the MIB.

In a one-boot Golf test, I switched the iPhone's Wi-Fi off and back on. The Mac was disconnected from the Golf hotspot, and no manual invitation was sent. The iPhone returned to Wireless CarPlay without a new Bonjour service announcement between the two sessions. Relative to the recorded end of the first session, the MIB logged the accepted invitation at 4.505 seconds, the wireless connection at 4.664 seconds and `RECORD` at 11.271 seconds. Those times do not measure the interval from the Wi-Fi switch to the first visible frame.

R3 was subsequently selected for persistent use with the preceding R2 state backed up. The one-boot test established this recovery path in the vehicle; the first persistent follow-up still required its own start check. [The later R5 revision](dec13-dec14-r5-usb-and-control.md) built on this path.

## Evidence boundary

Host and ARM/QNX checks exercised synthetic service loss, endpoint changes, USB precedence and bounded retry decisions. The vehicle run demonstrated one real recovery without a Mac invitation. It did not establish a success rate for every Wi-Fi interruption, sleep/wake cycle or iOS network state. The [selected event summary](../../../evidence/phase-s/dec13-dec16-redacted.md) keeps the sequence without publishing device identifiers or raw captures.
