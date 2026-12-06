# Phase A1 — Wi-Fi pairing gate

- **Performed:** 19 November 2026, approximately 23:06 CET
- **Setup:** iPhone and Mac on the same local Wi-Fi network; temporary Mac receiver
- **Result:** the control invitation received `200 OK`; the iPhone made no receiver connection during the 40-second observation window

[Phase 2b](../p0480-iap2/phase-2b.md) established that iOS accepted a Bluetooth transport announcement inside a wired iAP2 session. A1 asked whether a test receiver advertising pairing features would then receive a wireless `/pair-setup` request. The test used the Mac and iPhone, with no change to the head unit.

## Method

The iPhone and Mac joined the same local Wi-Fi network, separate from the Golf hotspot. The iPhone was connected to the Mac by USB. A brief prior connection to the Golf made the iPhone's `_carplay-ctrl._tcp` service available for the test. The Mac receiver listened on Wi-Fi only and advertised pairing-capable AirPlay features (`0x444C0B80,0x14061`) with `pi` and `pk` fields.

The Mac sent a CarPlay Control API invitation to the iPhone's current Wi-Fi address and observed the temporary receiver for 40 seconds. The question was whether the iPhone would connect and begin `/pair-setup`. The earlier [Control API probe](../p0480-iap2/control-api-probe.md) supplied the comparison: when the temporary receiver was reachable over USB, iOS connected and began `/auth-setup`.

## Observations

| Signal | A1 observation |
| --- | --- |
| Control invitation | `HTTP/1.1 200 OK` |
| iPhone callback to the Wi-Fi-only receiver | 0 in 40 seconds |
| `POST /pair-setup` from the iPhone | 0 |
| `POST /auth-setup` from the iPhone | 0 |
| Receiver reachability | Another AirPlay client sent two `GET /info` requests |

The [redacted event summary](../../../evidence/phase-a/a1-redacted.md) is derived from the private service-discovery, invitation, and receiver logs. It preserves the response and callback counts without client addresses, service instance names, receiver identifiers, or pairing keys.

## Interpretation

The `200 OK` establishes that the iPhone's control endpoint accepted the invitation request. A receiver connection would have been the next observable step; none occurred during this trial. The two `/info` requests show that the Wi-Fi receiver answered another client's discovery traffic. They are not iPhone pairing attempts.

A1 therefore stopped **before receiver pairing**. It did not test whether iOS would accept `/pair-setup` or which cryptographic steps the receiver would need. The setup also omitted the vehicle's Bluetooth iAP2 start and WLAN transition. The missing callback could relate to those steps, the Apple information element in the AP beacon, or the synthetic receiver identity; this run did not separate those possibilities. The result motivated the subsequent Bluetooth-side work in Phases B and C.
