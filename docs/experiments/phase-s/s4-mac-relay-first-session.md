# S4: wireless SAL session path, before HMI recognition

**Performed:** 10 December 2026. **Evidence:** MIB logs, Mac relay trace, and user observations. **Transport:** iPhone cabled to the Mac, relay to the MIB; the MIB had no USB-iAP2 session for this wireless receiver path.

An initial invitation timed out because the iPhone was not advertising `_carplay-ctrl._tcp` to the Mac. A brief wired CarPlay session on the Golf and a pause supplied the expected starting condition. The iPhone's Wi-Fi was off for this stage, so the Mac controlled the test receiver path.

In the first successful S4 attempt, the Part S library accepted the wireless control connection, reported `Connected` to the HMI, and waited for `startService`. The HMI supplied screen and control configuration; the SAL entered the connection path, created its missing iAP2 service object, and continued even though no USB iAP2 endpoint existed. The receiver reached `/auth-setup`, stream `SETUP`, `/info`, `RECORD`, and `/command`. The Mac relay observed the **screen stream setup** and translated paired media. The receiver created an H.264 context and started HID. This was the first vehicle evidence for the F2 media hypothesis.

The HMI took the display back after about four seconds. The iPhone ended the screen stream while the control session continued. The MIB showed a CarPlay loading screen briefly, then returned to App-Connect without listing the new wireless device. A visible, sustained CarPlay image had **not** yet been achieved in S4. The working hypothesis H13 was that the HMI needed a `Started` status tied to a known device identity.

Stopping the relay ended the session cleanly: the normal completion hook stopped the temporary iAP2 service, sent HMI `Disconnected`, and returned the manager to `Idle`. A later invitation in the same boot received `200 OK` but no new receiver connection within 40 seconds; its reason remained open. A wired CarPlay control session still used the original USB path. After a button restart, checks found the original SAL and normal wired CarPlay, calling, media, and navigation.

S4 established the SAL path and screen-stream arrival, while [S4c](s4c-vehicle-session.md) tested the HMI-recognition fix. See [selected redacted events](../../../evidence/phase-s/s3b-s4b-redacted.md).
