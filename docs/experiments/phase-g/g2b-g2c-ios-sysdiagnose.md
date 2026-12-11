# Phase G2c/G2b — iOS endpoint reuse and direct MIB contact

- **Historical analysis:** 5 December 2026
- **Starting point:** [G2c pairing success](g2c-transient-pairing.md) and [G2b ambiguous control](g2b-ambiguous-control.md)
- **Evidence:** private iPhone sysdiagnose, summarized in the [redacted timeline](../../../evidence/phase-g/g2b-g2c-ios-redacted.md)

For G2c, iOS created a Wi-Fi CarPlay endpoint for the pairing-capable Mac receiver. The explicit control invitation set a **pending autoconnect**. iOS then completed transient pairing and reported server authentication. Roughly ten seconds after the unanswered `/auth-setup`, its MFi authentication stage timed out. This aligned the iPhone log with the Mac's decrypted first request.

The sysdiagnose also resolved G2b. When the Mac later advertised stock-like TXT under the **same device ID**, iOS logged an endpoint update that it **ignored**. It retained the already accepted pairing-capable endpoint and connected to the newly resolved service port using that endpoint's pairing behavior. Thus G2b did not test how iOS would treat stock-like TXT as a fresh endpoint. The exact individual contribution of feature bits versus `pi`/`pk` remained open.

After the Mac receiver disappeared, iOS reactivated the accepted endpoint on an explicit internal request. It resolved the stock MIB service under the same ID and connected to the MIB receiver **without a new control invitation**. It sent `/pair-setup`; the stock receiver returned `404 Not Found`. This repeated. The observation established that the MIB receiver was reachable over WLAN and identified the immediate missing endpoint. It also narrows the invitation rule: G2a had no pending autoconnect during its first discovery; after G2c accepted and cached an endpoint, later internal reconnects could occur without a fresh invitation.
