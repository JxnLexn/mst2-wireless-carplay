# Phase S0–S3: selected redacted events

These short event sequences are transcribed from the 6 December vehicle test record. They omit process identifiers, timestamps, device identifiers, private paths, and raw traffic. The complete captures remain private.

```text
S0  original SAL and libc match the offline reference
S0  /dev/usb/iAP2 absent without USB; present during wired CarPlay

S1  selector dry run -> original SAL
S1  after button restart -> original SAL, no armed marker

S2  Part S loaded in sal.main
S2  original hook bytes verified
S2  init patch=0 sal=0 started=0

S3  patch R=applied G=applied A=applied
S3  USB session 1: R w=0 -> G w=0 usb=1 -> finalized -> Idle
S3  USB session 2: R w=0 -> G w=0 usb=1 -> finalized -> Idle
S3  A hook: no event in either normal teardown
```

The absence of `A` prompted the offline correction described in the [S0–S3 report](../../docs/experiments/phase-s/s0-s3-vehicle-validation.md). The event labels are readable summaries, not byte-for-byte copies of the original log lines.
