# S6a: autonomous wireless session on the Golf MIB

**Performed:** 11 December 2026, in two one-boot vehicle runs after offline library updates U5 and U6. **Evidence:** MIB library and SAL logs, user checks of picture, music, Siri and a call, and a read-only post-restart check. A brief USB CarPlay prelude was used. The Mac did not announce, invite, pair or relay the session.

## U5: announcement, invitation and media without a Mac

The MIB registered its pairing-capable `_airplay._tcp` service on all interfaces. Its invitation worker found the iPhone's `_carplay-ctrl._tcp` service and received `200 OK`. The iPhone then completed transient pairing with the MIB, sent `/auth-setup`, and started picture and AAC music over the Golf hotspot. This resolved the earlier interface-bound mDNS registration problem for the tested all-interface mode. The ELD codec reserve also shortened opening of a Siri stream in the recorded run.

The USB prelude was not seamless: wireless invitations raced with USB startup and two connections were rejected while the USB service existed. Once the cable was removed, the subsequent wireless session continued without a Mac. During this first run the MIB's application watchdog restarted the display manager. The diagnostic command had read the full system log while the unit was busy, and that read was the largest observed CPU consumer at the time. The project therefore switched to the library's lightweight log view during a live session. A later button restart selected the original services.

## U6: confirm the vehicle microphone

The first run's audio bridge showed no microphone packets. Offline tracing found that the stock plug-in sent microphone RTP directly toward the iPhone, bypassing the bridge. U6 intercepted that path during a wireless session, converted the plug-in's PCM to AAC-ELD, and encrypted it for the iPhone. The next one-boot vehicle run again obtained a Mac-free wireless session with picture and music. The log counted vehicle microphone packets converted and sent to the iPhone; the user confirmed Siri understood speech through the vehicle microphone and that a phone call used it. This run used the lightweight log view and had no watchdog restart.

Plugging the iPhone into USB during the wireless session remained a functional gap. The SAL saw an Apple device but started it as an iPod instead of starting USB CarPlay; the wireless session continued. After the wireless session ended, USB CarPlay required unplugging and reconnecting the cable. The one-boot marker was consumed, and a button restart was checked to select the original wireless adapter and SAL.

This is the first tested session in which the Golf itself handled Bluetooth handoff, announcement, invitation, pairing, picture, audio and microphone return. It does not establish an automatic cold start without the USB prelude or a reliable USB handoff. [S6u](s6u-usb-handoff.md) addresses the latter.

Selected redacted event summaries are [here](../../../evidence/phase-s/s4d-s6u-redacted.md).
