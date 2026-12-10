# V4 — redacted vehicle event sequence

This is an aggregate of the private 23 November 2026 record. It contains no Bluetooth addresses, raw HCI payloads, proprietary binaries, or full service logs.

| Stage | Observed event |
| --- | --- |
| V0 | Original WA running; no `armed` selection |
| V1 | V4 copy uploaded, hashed, renamed, and left inactive |
| V2 start | One-boot selection consumed; hands-free and audio connected |
| V2 outgoing requests | Three `function=0x1` SPP requests after stock phonebook/message calls |
| V2 module replies | Three immediate `status=0x5` / `system_busy` confirmations |
| Later iPhone capture review | Channels 8, 13, and 2 observed; no channel-1 opening in the V4 run |
| Conditional V3 | Not run; no SPP connection established |
| Return evidence | Later V5 V0/V1 preflight found original WA selected after restart with no `armed` marker; no dedicated V4 return log was recorded |

The result isolates request timing as the next issue. It does not measure the iPhone's behavior on an SPP link.
