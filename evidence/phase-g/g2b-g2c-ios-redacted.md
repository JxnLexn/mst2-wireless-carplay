# G2c/G2b iOS sysdiagnose redacted timeline

This timeline paraphrases private iPhone logs from 5 December 2026. Device IDs, network addresses, ports used only for the local receiver, and raw pairing material are omitted.

| Relative step | iOS observation |
| --- | --- |
| 1 | Pairing-capable Mac receiver becomes a Wi-Fi CarPlay endpoint with control support. |
| 2 | Control invitation sets pending autoconnect; iOS completes transient M1–M4 and authenticates the test server. |
| 3 | MFi stage times out because the Mac receiver does not answer `/auth-setup`. |
| 4 | After the Mac service disappears, iOS reactivates the accepted endpoint and resolves the stock MIB service under its shared device ID. |
| 5 | iOS connects directly to the stock MIB receiver and sends `/pair-setup`; the receiver returns `404 Not Found`. This happens again. |
| 6 | G2b's stock-like TXT announcement is logged as an ignored update to the already accepted endpoint; the phone still attempts transient pairing. |

The shared device ID is why G2b cannot measure fresh acceptance of stock-like TXT. The direct MIB request confirms network reachability but not a working pair or CarPlay session.
