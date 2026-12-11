# S4c: sustained CarPlay session on the MIB

**Performed:** 10 December 2026. **Evidence:** MIB and relay logs, user-observed image and controls, media and microphone checks, cleanup, and a wired CarPlay control. **Transport:** iPhone to Mac over USB, Mac to MIB over the Golf network; no USB-iAP2 connection from the iPhone to the MIB.

S4c added HMI `Started` with the known USB device identifier to the [S4 session path](s4-mac-relay-first-session.md). The identifier stayed in private device configuration and is not published. Two brief wired CarPlay starts prepared the iPhone's short-lived control-service advertisement for the Mac invitation. The library then accepted the wireless receiver connection, initiated the SAL path, and reported `Started` to the HMI.

The iPhone's CarPlay picture appeared on the MIB and remained visible. Touch and rotary controls affected that picture. Music played. Siri used the MIB microphone and produced a working speech-recognition interaction. The Mac relay handled transient pairing and translated the paired media formats for the stock receiver. The iPhone created a fresh audio port on changes between music and Siri; this was later incorporated into the offline media-library work. H13 was supported: HMI recognition required `Started` with the known device identity in this setup.

The session ended after about two minutes when the Mac relay was stopped. The normal SAL completion path removed the temporary iAP2 service, told the HMI `Disconnected`, and returned to `Idle`. A subsequent wired CarPlay session worked normally, and the HMI device list showed no extra entry to the user. After a button restart, the original SAL was selected and the usual wired functions were reported normal.

This was a functioning CarPlay session **on the MIB display and controls** without the MIB's USB-iAP2 path. The iPhone still had a USB cable to the Mac, and the Mac performed invitation, pairing, and media translation. [S4b](s4b-wireless-picture.md) changed the iPhone-to-Mac leg to the Golf's Wi-Fi. Selected redacted events are [here](../../../evidence/phase-s/s3b-s4b-redacted.md).
