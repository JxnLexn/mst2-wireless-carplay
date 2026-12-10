# Phase E2 — selected, redacted vehicle events

This is a summary of the contemporaneous private 20 November 2026 record, not a verbatim service log. The 71-byte IE, Bluetooth address, raw 256-byte windows, generated code, patched executable, and full logs are excluded.

| Stage | Observed event |
| --- | --- |
| E2a | Stock wireless adapter running; no armed selection |
| E2b preflight | 20/20 pings received at each of 56, 1,472, and 4,000-byte payloads |
| E2b staging | `wa.adfc` and updated gate uploaded; hashes and shell syntax checked; unarmed dry run selected stock |
| E2c start | One-boot `adfc` selection consumed; round 1 began about 13 seconds after WA start |
| Baseline | Cached and uncached dispatcher and router table matched image; three RAM windows saved |
| Write | 168/168 `adf4` replies had status zero; sequential write completed in about three seconds |
| Immediate readback | 672 code bytes matched; 96 trailing bytes matched baseline; router table matched stock |
| Delayed readback | About 303 seconds later, code, trailing bytes, and router table still matched |
| Completion | 182 total requests, 168 writes; no reported `0xa0fe`, wrong reply length, or observed timeout |
| Service check | Hotspot, Mac connection, Telnet, and ping worked; hands-free and wired CarPlay not individually checked |
| Ignition observation | Brief ignition-off suspended the MIB; the `adfc` process and log remained on resume |
| E2d | Long-press MIB restart selected the stock WA; no armed selection remained |

E2 never redirected the router entry, so it did not test execution of the written code.
