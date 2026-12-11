# S4b: wireless CarPlay picture and controls in the Golf

**Performed:** 10 December 2026. **Evidence:** Bluetooth/iAP2, MIB receiver, Mac relay and iOS diagnostic observations, user checks, cleanup and a wired control. **Transport:** iPhone joined the Golf Wi-Fi without a cable; the Mac remained an active relay.

The one-boot Bluetooth probe first completed the previously established iAP2 handoff and provided the Golf hotspot credentials. The iPhone joined that hotspot and announced its CarPlay control service. A brief wired CarPlay session on the MIB supplied the known HMI device identity; the iPhone remained on the Golf Wi-Fi afterwards. A Mac invitation then brought the iPhone to the Mac relay over Wi-Fi. Transient pairing, receiver authentication, control setup, and screen-stream setup completed, while the Part S library created the SAL/HMI session and reported `Started`.

**Observed on the vehicle:** the MIB displayed the iPhone's CarPlay picture and accepted touch/rotary input. The user described it as reasonably fluid with occasional stutter. The iPhone was not plugged into USB. The Mac still performed the invitation, pairing, and media relay, so this was a mediated prototype rather than integrated Wireless CarPlay on the MIB alone.

**Audio did not start.** Music produced no sound. The iPhone showed itself rather than CarPlay as the output device, and the relay saw no audio stream `SETUP`. The initial real-time statement that music and Siri worked was corrected after those functions were checked; they had worked in S4c, not in this S4b run. The later iOS sysdiagnose placed the failure immediately after the MIB's `/info` response: iOS could not build telephony audio formats for the wireless session. The same receiver information did not cause that error in the USB-path sessions that evening. This supports H14 as the next audio question; it does not yet show which alternative format description iOS will accept.

Stopping the relay produced a clean normal teardown and HMI `Disconnected`. Wired CarPlay with sound worked afterwards. A later button restart selected the original SAL and wireless adapter. The final script-level functionality questionnaire was not completed because the user had left the vehicle; that limit is retained in the record.

The [H14 preparation](h14-audio-preparation.md) describes the next offline tests. Selected redacted events are [here](../../../evidence/phase-s/s3b-s4b-redacted.md).
