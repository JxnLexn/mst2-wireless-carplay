# Phase G3 — return to the original adapter

- **Historical vehicle check:** 5 December 2026
- **Starting point:** [G2c/G2b iOS analysis](g2b-g2c-ios-sysdiagnose.md)

A full button restart selected the original wireless adapter from its factory path. The one-boot marker was absent, and the start history showed no further probe start after G1. The user confirmed hands-free operation and wired CarPlay worked normally. The V7c-1 copy remained inactive on the unit.

This closed the G vehicle counterprobe. It had established that the iPhone could join the hotspot, accept a pairing-capable test receiver, complete transient pairing, and contact the stock MIB receiver over WLAN. The stock receiver still lacked `/pair-setup` and returned `404` to that request.
