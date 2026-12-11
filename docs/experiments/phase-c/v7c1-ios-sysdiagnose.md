# Phase V7c-1 — iOS rejects the stock receiver description

- **Historical analysis:** 5 December 2026
- **Starting point:** [V7c-1 vehicle run and return](v7c1-v3-return.md)
- **Evidence:** privately captured iPhone sysdiagnose, summarized in the [redacted timeline](../../../evidence/phase-c/v7c1-ios-sysdiagnose-redacted.md)

After Bluetooth authentication, iOS accepted the WLAN credentials, marked the Golf hotspot as a CarPlay network, and initiated a **wireless reconnect**. Its AirPlay service advertised `_carplay-ctrl._tcp` and searched for the vehicle's `_airplay._tcp` receiver by Bonjour. It found the stock MIB receiver but rejected its endpoint description as `kAPEndpointDescriptionError_Unsupported` (`-71754`). The attempt then timed out before session setup. A later control invitation to that receiver failed to find a matching endpoint because iOS had already discarded it.

The iPhone began receiver discovery itself after joining the hotspot. The later [G2a sysdiagnose](../phase-g/g2a-ios-sysdiagnose.md) showed that discovery alone did not set a pending autoconnect in that test. The first-session invitation question was therefore still open at this stage and was tested in G2c.

The log did not state which exact part of the receiver description was unsupported. The pairing feature bits and `pi`/`pk` fields were the leading candidate: a Mac test receiver advertising them had received `POST /pair-setup`, while the stock receiver had not. A controlled same-identity comparison was the next step. This sysdiagnose established the rejection point, rather than proving the individual missing field.
