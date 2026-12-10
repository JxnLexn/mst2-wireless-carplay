# Phase E2c–E2d — 672-byte RAM write and return to stock

- **Performed:** 20 November 2026, following [E2a–E2b staging](e2-e2a-e2b-staging.md)
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T, UGZZF `X101A_D408`
- **Result:** the pre-handler bytes were written and retained for five minutes; the dispatch table stayed unchanged; a later MIB restart selected the original wireless adapter

After separate approval, the user selected `adfc` for one boot and restarted the MIB with its power button. The selection was consumed. The first round began about 13 seconds after the wireless adapter started, following the AP-start response. The cached dispatcher, its uncached alias, and router table matched the expected image. The candidate RAM baseline matched earlier E0, E1, and O8 observations; O8 had shown that this free window need not be cleared by a module reboot.

The probe issued **168 sequential `adf4` writes** in about three seconds. Every reply reported status zero. Its readback matched all 672 code bytes; the remaining 96 bytes in the three sampled windows matched the saved baseline. The router table also matched the original image. A second read round about 303 seconds later showed the same code, trailing bytes, and table. The run completed **182 requests, 168 of them writes**, without a reported module error, malformed reply, or observed timeout. The [selected redacted events](../../../evidence/phase-e/e2-vehicle-redacted.md) keep these counts without the IE or raw RAM contents.

The hotspot remained available during the run, with the Mac connected and Telnet and ping working. Bluetooth hands-free and wired CarPlay were **not individually checked during this E2 boot**. After the second round, a brief ignition-off interrupted Telnet, but the MIB resumed with the `adfc` process and its log still present. That observation shows the brief ignition-off was not a full MIB restart; it does not measure whether the module itself lost power.

For E2d the user performed a long-press MIB restart. The following status check found the original wireless adapter running, no armed selection, and the E2 copy inactive. The written bytes may remain in an uncleared RAM window, but no E2 step redirected the router table. E2 therefore established the write and readback path, while execution of the pre-handler and the actual beacon effect remained questions for E3.
