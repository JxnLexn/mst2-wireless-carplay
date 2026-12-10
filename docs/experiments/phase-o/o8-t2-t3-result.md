# Phase O8 T2–T3 — measure the module boot and return to stock

- **Performed:** 20 November 2026, following [T0–T1 staging](o8-t0-t1-staging.md)
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T, UGZZF `X101A_D408`
- **Result:** during the tested long-press MIB restart, the UGZZF RTOS also started anew; T3 returned to the original wireless adapter

Before T2, the connection check showed no packet loss for tested ping payloads up to 1,400 bytes, and Telnet and FTP were reachable. After separate approval, the user armed the historical read-only `adft` copy and restarted the MIB by holding its power button. The one-boot selection was consumed. The probe completed all five `adf0` reads in three rounds. Its dispatcher window matched the image, with no reported `0xa0fe`, wrong reply length, or observed timeout.

## Clock observations

`SYSTIM` is the module RTOS time counter; `wa_ms` is elapsed time since the probe registered in the wireless-adapter process. The [redacted T2–T3 record](../../../evidence/phase-o/o8-t2-t3-redacted.md) keeps the measured numbers while excluding the rest of the time block and raw memory replies.

| Sample | Module `SYSTIM` in ms | `wa_ms` | Ticks since prior | WA ms since prior |
| --- | ---: | ---: | ---: | ---: |
| Round 1, read 2 | 15,765 | 13,081 | — | — |
| Round 1, read 3 | 15,818 | 13,140 | 53 | 59 |
| Round 2, read 4 | 316,748 | 314,054 | 300,930 | 300,914 |
| Round 3, read 5 | 917,035 | 914,325 | 600,287 | 600,271 |

The longer intervals correspond to about **1.00005** and **1.00003 ticks per millisecond**. The high counter part was zero in every sample. Across the roughly fifteen-minute run, `SYSTIM - wa_ms` remained about **2.68–2.71 seconds**. The module RTOS therefore began just before this wireless-adapter process during the tested MIB boot, rather than continuing an older uptime. This resolves O8 for the tested **long-press MIB restart**.

Offline reset-code analysis showed that the module copies its RAM code and router dispatch table from Flash before starting the RTOS. The new RTOS uptime therefore supports the conclusion that this restart reran that copy path and would clear a volatile router-table redirect. T2 did not itself install a redirect or read the dispatch table after a patched boot. The E0/E1 observation that the candidate RAM bytes persisted across starts remains consistent with the reset routine leaving that particular window uncleared; saved code bytes could remain inert when the original table is restored.

The user reported normal hotspot service, a Bluetooth hands-free call, and wired CarPlay during T2. The test did not determine what triggers the module reset internally, whether restarting only the wireless-adapter process suffices, or what happens when the vehicle ignition is switched off.

For T3, the user restarted the MIB again. The subsequent status check showed the wireless adapter running from its original executable path, no armed selection, and no new start of the `adft` copy. The staged probe and gate remained inactive. The vehicle used the original private artifact; the [public reconstruction](o8-module-clock-preparation.md) was verified offline separately.
