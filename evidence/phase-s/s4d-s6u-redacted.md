# S4d–S6u: selected redacted event sequences

These are annotated summaries of the 11 December vehicle records. They preserve experiment order and outcomes while omitting device identifiers, network addresses, keys, payloads, precise timestamps and private paths. They are **not** verbatim log excerpts. Full raw captures remain private.

```text
S4d  typed /info -> iOS telephony format error -> no audio SETUP
S4d  AAC-ELD /info -> telephony passes; default audio format error
S4e  AAC-LC added -> per-role formats pass; stream-format rejection
S4f  compact wireless /info -> music SETUP type 102 -> AAC translated to PCM
S4f  first audible music in Golf -> heavy rebuffering
S4f  paced/ordered relay -> fewer rebufferings; intermittent gaps remain
S4g  combined WMM + Bluetooth probe -> hotspot join, pairing, picture, music
S5a  interface-bound Bonjour registration -> no usable MIB announcement
S5a  Mac announcement + invitation -> iPhone pairs directly with MIB
S5a  MIB decrypts control/media -> picture and music; Siri transition issues
S6a  MIB announces + invites -> 200 OK -> pairing -> picture and music
S6a  full system-log read during session -> high CPU -> display watchdog restart
S6a  microphone interception -> vehicle PCM encoded/encrypted for iPhone
S6a  user confirms Siri and phone call through vehicle microphone
S6u  first cable insertion -> no USB insertion hook event; wireless continues
S6u  next insertion -> wireless closes -> ordinary USB CarPlay starts
S6u  cable removed -> wireless session returns in same boot
S6u  cable present at boot -> wireless invitation suppressed -> USB CarPlay
S6u  later unplug -> skipped control service yields no invitation
S6u  diagnostic Mac invitation -> wireless session starts immediately
```

The [audio](../../docs/experiments/phase-s/s4d-s4g-wireless-audio.md), [MIB receiver](../../docs/experiments/phase-s/s5a-direct-mib-receiver.md), [autonomous session](../../docs/experiments/phase-s/s6a-autonomous-mib-session.md), and [USB handoff](../../docs/experiments/phase-s/s6u-usb-handoff.md) reports give the interpretation and test limits.
