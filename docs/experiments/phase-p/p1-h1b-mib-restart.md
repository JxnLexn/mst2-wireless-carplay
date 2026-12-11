# Phase P1 H1b — the MIB restarts after SETUP without USB enrollment

- **Historical vehicle run:** 5 December 2026, approved H1b comparison
- **Starting point:** [H1 missing-HID diagnosis](p1-h1-ios-hid.md)
- **Vehicle file changes:** none

The first H1b attempt waited 60 seconds after the short wired-CarPlay session. By then the iPhone's `_carplay-ctrl._tcp` service had disappeared, so the run stopped before invitation and nothing happened at the MIB.

In the second attempt, the iPhone moved to the Mac immediately after the wired session. The MIB log showed the USB session end followed by `HID stopped` about 14 ms later, **before** the invitation. Transient pairing and `/auth-setup` succeeded as in H1, with the MIB returning `200 OK`. On the same first SETUP request, the MIB closed the connection without a response. Shortly afterward its AirPlay port and Telnet were unavailable, and the user observed a full head-unit restart.

This invalidated the simple H12 explanation that H1 only ran before a prior HID teardown had completed. The restart made the immediate RAM log unavailable. The historical team suspended further relay-to-MIB runs pending a read-only review of the persisted crash/session records. The head unit returned to its original files after restart. A separate offline disassembly later identified a null `EAPService` pointer in the SAL session-created path.
