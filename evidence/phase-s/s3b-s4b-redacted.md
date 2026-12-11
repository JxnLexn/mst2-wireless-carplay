# S3b–S4b: selected redacted event sequences

The following sequences are condensed from the 10 December test record. Device identity, private paths, network identifiers, timestamps, keys, payloads, and full logs remain private. These are annotated event summaries, not byte-for-byte copies of the original captures.

The separate [redacted SAL excerpt](s4c-s4b-sal-redacted.log) preserves selected original log lines from S4c and S4b, with timestamps and socket descriptors removed.

```text
S3b  USB run 1: R w=0 -> G usb=1 -> A w=0 -> finalized -> Idle
S3b  USB run 2: R w=0 -> G usb=1 -> A w=0 -> finalized -> Idle
S3b  USB run 3: R w=0 -> G usb=1 -> A w=0 -> finalized -> Idle
S3b  F (failed-session hook): no event

S4   wireless receiver connection accepted -> HMI Connected
S4   HMI startService -> G creates temporary iAP2 service
S4   control setup -> screen stream setup -> HID started
S4   HMI takes screen back after about 4 seconds
S4   A cleanup -> HMI Disconnected -> Idle

S4c  HMI Started with known device identity
S4c  sustained image and controls -> media audio -> Siri microphone
S4c  A cleanup -> HMI Disconnected -> Idle

S4b  iPhone joins Golf Wi-Fi -> Mac invitation -> pairing
S4b  screen stream setup -> MIB image and controls
S4b  no audio stream setup; iPhone retains its own audio output
S4b  iOS diagnostic: audio formats could not be created for telephony
S4b  A cleanup -> HMI Disconnected -> Idle
```

Selected iOS diagnostic strings from S4b, with surrounding identifiers removed:

```text
APCarPlayAudioFormatsCopyFormatsForAudioType: false condition
Error in creating formats for type 100 / telephony
APCarPlayAudioFormatsCreate: kParamErr
```

See the [S3b](../../docs/experiments/phase-s/s3b-vehicle-validation.md), [S4](../../docs/experiments/phase-s/s4-mac-relay-first-session.md), [S4c](../../docs/experiments/phase-s/s4c-vehicle-session.md), and [S4b](../../docs/experiments/phase-s/s4b-wireless-picture.md) reports for interpretation and limitations.
