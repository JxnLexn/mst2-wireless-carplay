# Phase P — plan the pairing library and Mac relay

- **Historical plan:** 5 December 2026, after [G completed](../phase-g/g3-return.md)
- **Status at this point:** design only; no SAL library installed on the vehicle

G showed the pieces missing between a CarPlay-capable Wi-Fi join and the stock receiver: a receiver description that iOS accepts, transient `/pair-setup`, the encrypted control channel, and a control invitation that starts the initial connection. Media encryption and the stock receiver's behavior after `/auth-setup` were still open.

The first design proposed a preload library in `sal.main`. It would recognize AirPlay control sockets, handle `/pair-setup` itself, decrypt subsequent requests before handing them to the stock plug-in, encrypt responses, adjust Bonjour TXT, and eventually invite the iPhone through `_carplay-ctrl._tcp`. It aimed to keep the original receiver and service binaries intact. A Mac relay would precede the in-unit library: pairing and encryption would run on the Mac while the MIB received plaintext requests. This would test the stock plug-in's later protocol path without installing the library.

| Stage | Intended evidence |
| --- | --- |
| **P0** | Offline control-socket call path, QNX build and crypto core, plus USB behavior with pairing features. |
| **P1** | Mac relay to the stock MIB receiver; inspect `/auth-setup`, `/info`, SETUP, and media-port behavior. |
| **P2** | Build the MIB preload library in separately enabled pieces. |
| **P3** | Host and QEMU checks for loading, framing, buffering, error paths, and runtime cost. |
| **P4 / L0–L5** | Separate vehicle gates, from read-only inventory and inactive staging through a one-boot load, pairing, invitation, and complete session. |
| **P5** | Only after a complete session: integrate the working pieces and address 2.4 GHz Bluetooth, WMM, and firewall behavior. |

The plan explicitly separated the Mac relay from the in-unit library. It left the exact socket interception path, USB pairing-bit behavior, media crypto, and hardware performance to tests. Later H1/H1b results found an additional SAL initialization requirement and changed the implementation path; this page records the design at its original decision point.
