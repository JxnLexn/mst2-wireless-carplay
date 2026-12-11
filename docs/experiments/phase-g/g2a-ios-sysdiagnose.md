# Phase G2a — iOS accepts the endpoint but has no pending autoconnect

- **Historical analysis:** 5 December 2026
- **Starting point:** [G2a no-connection observation](g2a-no-connection.md)
- **Evidence:** private iPhone sysdiagnose, summarized without identifiers

After receiving the Bluetooth Wi-Fi credentials, iOS found `WCP-Golf` by Bonjour and **created a CarPlay endpoint** for it. The log recorded `CarPlayControlSupported: Y` and no `Unsupported` error. A later advertisement with the same device ID was treated as an update to that endpoint. The pairing-capable TXT description was therefore sufficient for endpoint acceptance in this run.

The session side then reported **no pending autoconnections** and `WiFi eligible: N`, with UUID mismatch, session-start timeout, and no remote IP in its diagnostics. The attempt ended in discovery phase. The earlier conclusion that an accepted description alone would trigger the first receiver connection was incorrect for this run. An explicit control invitation was the next targeted test. It would set a pending autoconnect entry for the vehicle's device ID.

The comparison did not isolate whether the pairing feature bits, `pi`/`pk`, or their combination caused endpoint acceptance; those attributes varied together.
