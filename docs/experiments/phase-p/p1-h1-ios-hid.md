# Phase P1 H1 — iOS aborts when HID devices are absent from /info

- **Historical analysis:** 5 December 2026
- **Starting point:** [H1 relay result](p1-h0-h1-relay-result.md)
- **Evidence:** private iPhone sysdiagnose and MIB AirPlay log

The iPhone accepted the MIB MFi certificate, completed first SETUP, and reached RECORD. It noted that the device ID in `/info` differed from the Mac test receiver's Bonjour ID, but retained the original ID. Immediately after RECORD, iOS logged an `APHIDClientCreate` failure and endpoint activation error `-72043`, then sent TEARDOWN. In a short wired-CarPlay comparison, it created five HID devices after RECORD and continued the session.

The MIB log for the relay session contained `_HIDCopyDevices … kNoMemoryErr` while composing `/info`; that error was absent from the preceding USB session. The preceding USB session's HID teardown appeared to complete only after the relay session had ended. The working hypothesis **H12** was that the short USB session had left HID resources temporarily unavailable. The next H1b run was designed to wait for `HID stopped` before inviting the iPhone again. If HID devices were still absent, the cause would likely lie in the MIB's USB-triggered setup path rather than simple teardown timing.

This analysis identified the iPhone's immediate reason for the H1 teardown. It did not yet prove why the MIB lacked the HID devices.
