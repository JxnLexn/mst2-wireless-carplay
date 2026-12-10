# Phase V6 — complete the Bluetooth iAP2 link handshake

- **Historical preparation:** 23 November 2026, following the V5 channel-1 result
- **Public reconstruction:** separate `probe-v6` build and synthetic host checks
- **Vehicle state during preparation:** unchanged

V5 reached the iPhone's Wireless iAP service, exchanged the six-byte iAP2 detection sequence, and then stopped sending. V6 retained the same bounded outgoing SPP request and changed the protocol stage after connection:

1. Send `FF 55 02 00 EE 10`; retry after 700 ms until the iPhone answers with that detection sequence.
2. Send the 29-byte link SYN from the earlier USB reference, using packet sequence number `0x24`; retry after 2 seconds until a matching SYN+ACK arrives.
3. Check the SYN+ACK header checksum and acknowledgement number. Send one nine-byte ACK with the iPhone's packet sequence number, then only log subsequent traffic.

The probe keeps a 20-packet limit per SPP session. Its receive callback records the next packet; transmission happens only after the stock `ParseMessage` call returns. The HIF trace is restricted to the `0x6xxx` family so ordinary phonebook messages do not consume its finite window.

The historical offline build and tests passed before the vehicle run. The [public reconstruction](../../../tools/README.md#phase-v6-bluetooth-iap2-link-handshake) is separately checked with synthetic packets and a user-supplied exact P0254 executable; its compiled hash differs from the private historical binary. [Offline verification](../../../evidence/phase-c/v6-offline-verification.md) lists the reproduction checks.

V6 deliberately stops at the link boundary. It can observe an identification request but does not answer it.
