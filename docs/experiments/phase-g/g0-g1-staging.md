# Phase G0–G1 — verify stock state and start the one-boot probe

- **Historical vehicle preparation:** 5 December 2026
- **Starting point:** [G counterprobe plan](g-counterprobe-plan.md) and [QNX preload runtime check](qnx-preload-runtime.md)

G0 was read-only. It found the original wireless adapter running from its original path, the one-boot marker absent, and the inactive V7c-1 probe matching its expected private hash. The existing start gate was still configured, while the installed iAP2 configuration retained the tested `[WiFi]` and `[bluetooth]` sections. The start history showed no additional V7c-1 probe run since the preceding test.

After the user's separate G1 approval, with the iPhone's Bluetooth off and USB disconnected, the historical runner armed the V7c-1 copy for one boot. A full button restart started that copy, consumed the marker, and left the fallback original available for the next boot. The probe reported successful configuration parsing, complete Wi-Fi fields (security type 2, channel 1), and SPP registration. G1 established that the prepared test environment was running. It did not yet measure the iPhone's connection to either Mac receiver variant.

The private status logs and configuration values were not published. The following G2a comparison was a separate active observation in the same one-boot session.
