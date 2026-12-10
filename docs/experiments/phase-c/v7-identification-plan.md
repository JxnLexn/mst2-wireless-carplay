# Phase V7 — plan Bluetooth iAP2 identification

- **Prepared:** 23 November 2026, after the [V6 link result](v6-v2-vehicle-result.md)
- **Status at this point in the research record:** offline plan and source review; V7a had not yet been built or run on the vehicle
- **Question:** will iOS accept an `IdentificationInformation` message sent over the Golf's Bluetooth iAP2 link?

V6 established the Bluetooth link and recorded the iPhone's repeated `StartIdentification` (`0x1D00`) request. V7 divided the next work into **V7a identification** and **V7b MFi authentication**. The intended V7a success signal was `IdentificationAccepted` (`0x1D02`) on that same Bluetooth link. A following `RequestAuthenticationCertificate` (`0xAA00`) would locate the authentication boundary.

## Reference and transport choice

Private USB session logs from 19 November showed this message order: `0x1D00` → `0x1D01` → `0x1D02` → `0xAA00` → `0xAA01` → `0xAA02` → `0xAA03` → `0xAA05`. An early identification packet was 305 bytes; the later Phase 2b packet was 380 bytes and included Bluetooth and Wi-Fi transport components. The [redacted reference](../../../evidence/phase-c/v7-identification-reference.md) records only message types and structural differences.

The Bluetooth candidate needed to describe the actual Bluetooth connection and Golf hotspot. The plan called for reading the installed `iap2.cfg` at runtime and constructing `0x1D01` from its accessory, Bluetooth, and Wi-Fi fields. The active Bluetooth component would advertise `TransportSupportsiAP2Connection`; the Wi-Fi component would describe CarPlay capability. This transfer of the transport flag from the USB reference to Bluetooth was a **hypothesis for V7a to test**, not an observed iOS requirement. A USB transport component would describe a different connection and was excluded from the planned Bluetooth packet.

## V7a implementation gates

Before a vehicle run, the plan required an offline review of the `0x1D01` fields and a decoder that checked the generated packet independently of its encoder. Device identifiers, Bluetooth address, Wi-Fi credentials, certificate data, and challenge data were to remain outside Git. Only capabilities supported by the proposed probe were to be announced.

V6's receive path logged follow-on packets without acknowledging them. V7a therefore needed a bounded link layer: packet-length and checksum validation, collection of split `0x6300` receives, PSN/PAN tracking, acknowledgements, retry limits, session-1 state, `0x6301` send confirmations, and `0x6302` flow control. Transmission was to happen after the stock `ParseMessage` callback returned. The proposed log would contain message IDs, lengths, and counters while omitting payloads.

The planned probe would acknowledge `0x1D00`, send one constructed `0x1D01`, and distinguish acceptance, rejection, and timeout. If `0xAA00` followed, V7a would acknowledge and record it without sending a certificate. Offline tests had to cover split and combined packets, duplicates, malformed lengths and checksums, wrong sequence or session numbers, lost acknowledgements, flow stop, send failure, and disconnect during transmission.

## Vehicle stages defined by the plan

| Stage | Planned action | Decision evidence |
| --- | --- | --- |
| V0 | Read current process path, hashes, one-boot marker, and installed configuration | Confirm the original adapter and expected configuration |
| V1 | Stage the independently verified V7a copy inactive | Confirm hash and continued stock execution |
| V2 | Select the probe for one boot and observe a Bluetooth-only iPhone session | Distinguish `0x1D02`, rejection, and timeout; observe whether `0xAA00` follows |
| V3 | Restart and inspect the stock process and basic functions | Confirm the one-boot return path |

Each vehicle stage required its own approval in the historical plan. This public plan records the decision gates; it does not initiate a vehicle action.

## V7b boundary

The USB path uses the MIB's MFi authentication coprocessor through `mm-ipod` and an I²C module. The plan did not establish a safe WA-process path to that chip. V7b required separate analysis of access, concurrency with USB CarPlay, timeouts, certificate transport, fresh challenge signing, and recovery. The private key remains in the chip. Its expected exchange was `0xAA00` → certificate `0xAA01`, `0xAA02` → fresh response `0xAA03`, then `0xAA05` on success.

An accepted identification or authentication would still leave the Wi-Fi handoff, discovery, receiver pairing, and CarPlay session startup to be tested. The next historical step after this plan was the offline V7a implementation.
