# Phase D0–D1 — prepare a bounded module-memory read

- **Performed:** 20 November 2026; D0 was read-only, D1 was separately approved
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T with UGZZF module `X101A_D408`
- **Result:** the `adf0` read probe was staged behind the inactive one-boot gate; the original wireless adapter remained selected

[The W-to-D transition](bridge-from-w.md) records the Apple IE difference and the limit of the Pi experiment. Offline analysis of the UGZZF SH-2A firmware then found HIF command `0xadf0`: an address and length request that returns memory bytes. D tested that route with five known windows before considering any module-RAM change.

## Read-only probe

The [source](../../../tools/wcp-bt/wcp_adf.c) registers only the `adf0` read request and reply and waits for AP-start response `0xa503`. It then sends at most five sequential reads, one request outstanding at a time, with no retry. It checks a ten-second response limit when another HIF message arrives; a completely silent module triggers no further request. The request uses WLAN HIF group 10. The probe checks reply length and the expected bytes; windows 1–4 stop the sequence on a mismatch. Window 5 is a mutable RAM table and is reported even if it differs.

| Read | Module address | Length | Expected source in the private image |
| ---: | --- | ---: | --- |
| 1 | `0x18010118` | 16 | Same Flash address; byte-palindromic request address |
| 2 | `0x183718d8` | 64 | Same Flash address; HIF group table |
| 3 | `0x1c110178` | 64 | Flash `0x1838f1b8`; RAM dispatcher copy |
| 4 | `0x1c112a5c` | 32 | Flash `0x18391a9c`; RAM copy helper |
| 5 | `0x1c1243a4` | 64 | Flash `0x183a33e4`; RAM command-table initial value |

The first address reads the same if its bytes are reversed. Reversing its length of 16 produces 4096, which the module rejects. This made a byte-order mistake visible at the first request. The source sends `adf0` as its sole read command; `adf3` and `adf4` belong to later investigations and are outside this build.

The [public P0254 profile](../../../tools/profiles/p0254t-wa-adf0.json) adds only the `ftime` import for the timeout to the earlier two-hook map. The [builder](../../../tools/wcp-bt/build.py) requires a user-supplied exact wireless-adapter executable and exact `X101A_D408` module image. It generates `adf_expected.h`, which contains selected OEM bytes, **inside the private output directory**. The public source, profile, and repository contain neither that generated header nor the module image. The [offline check record](../../../evidence/phase-d/d0-d1-offline-and-install-redacted.md) lists the build and verification results.

## D0 and D1 on the vehicle

D0 confirmed the original wireless adapter was running with no armed selection. After the user's D1 approval, the private runner uploaded the read-probe copy and updated gate under temporary names, checked their hashes and shell syntax, and moved them into place. A dry run without an armed selection still chose the original adapter. The live read test occurred in D2; D1 itself was an inactive installation. The public gate and file-set builder now support the separate `adf` mode for offline reproduction.
