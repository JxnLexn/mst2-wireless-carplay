# Phase D2–D3 — five module-memory reads and return to stock

- **Performed:** 20 November 2026, approved one-boot D2 read test and D3 restart
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T, UGZZF module `X101A_D408`
- **Result:** all five requested windows matched their expected bytes; the following restart ran the original wireless adapter

[D0–D1](d0-d1-read-probe-preparation.md) had staged a bounded `adf0` probe behind the one-boot gate. With separate D2 approval, the user armed the read copy and restarted the head unit. The gate selected `wa.adf` once and consumed the selection. The hotspot, Telnet, Bluetooth hands-free, and wired CarPlay worked in the user's checks during this boot.

## Read sequence

The probe registered an `adf0` request and reply in WLAN HIF group 10. Its `ParseMessage` hook saw WLAN responses, including AP-start response `0xa503`, which triggered the first read. Each reply carried the expected two-byte length field followed by exactly the requested number of data bytes. The next request was sent only after the previous reply had been checked. All five reads completed within the same second.

| Read | Module window | Comparison at the vehicle |
| ---: | --- | --- |
| 1 | Flash `0x18010118`, 16 bytes | Matched image |
| 2 | Flash `0x183718d8`, 64 bytes | Matched image |
| 3 | RAM `0x1c110178`, 64 bytes | Matched Flash source `0x1838f1b8` |
| 4 | RAM `0x1c112a5c`, 32 bytes | Matched Flash source `0x18391a9c` |
| 5 | RAM `0x1c1243a4`, 64 bytes | Matched initial Flash source `0x183a33e4` at this moment |

The run produced no `0xa0fe` error, incorrect reply length, or observed timeout. The [redacted D2–D3 record](../../../evidence/phase-d/d2-d3-redacted.md) reports statuses and lengths while excluding every returned firmware byte. It also keeps the user's function checks separate from the memory comparison.

## What D2 established

For this module and firmware, `adf0` accepted the five bounded reads without a test mode. The request layout, big-endian address and length fields, WLAN HIF path, and the selected Flash-to-RAM copy mappings matched the offline analysis. The result identifies the tested windows as byte-for-byte matches to the `X101A_D408` image; it is a five-window comparison rather than a full dump of module memory.

D2 sent read requests only. The behavior of `adf3` and `adf4` write commands remained for later, separately planned work. The Apple IE was not changed in this run.

## D3 return

After the user restarted the head unit again, the wireless adapter ran from its original executable path. The `armed` selection was absent, and no probe log lines appeared for that boot. The `wa.adf` copy remained staged but inactive. This confirms the one-boot return for the historical D run. The public source and offline build checks are recorded in [D0–D1](d0-d1-read-probe-preparation.md) and its evidence file; the vehicle result here came from the earlier private build.
