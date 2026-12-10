# Phase O8 T2–T3 — selected, redacted vehicle events

This summary comes from the contemporaneous private test record of 20 November 2026. It is not a verbatim service log. The raw 32-byte time blocks, firmware bytes, addresses of private network peers, credentials, and full captures are excluded.

| Stage | Observed event |
| --- | --- |
| T2 preflight | Tested ping payloads up to 1,400 bytes without loss; Telnet and FTP reachable |
| One-boot start | Approved `adft` selection consumed; read-only probe running after long-press MIB restart |
| Probe | Three rounds, five `adf0` reads; dispatcher matched image; no reported module error, wrong length, or observed timeout |
| First module clock | `SYSTIM` 15,765 ms while WA elapsed time was 13,081 ms |
| Later module clocks | `SYSTIM` 316,748 ms and 917,035 ms near WA elapsed times 314,054 ms and 914,325 ms |
| Rate and offset | About one tick per millisecond; module clock stayed roughly 2.7 seconds ahead of WA elapsed time; high word remained zero |
| User checks | Hotspot, Bluetooth hands-free call, and wired CarPlay reported normal |
| T3 | After another restart, original wireless-adapter path running, armed selection absent, `adft` copy inactive |

The clock establishes a new module RTOS start during the tested MIB restart. Restoring a dispatch-table entry is an inference from the separately analyzed reset-copy path, not a direct T2 hook test.
