# Phase G2a — pairing-capable Mac receiver gets no connection without invitation

- **Historical vehicle run:** 5 December 2026, same one-boot V7c-1 probe as G1
- **Starting point:** [G0–G1 staging](g0-g1-staging.md)

The Mac advertised `WCP-Golf` on the Golf hotspot with the vehicle's device ID, pairing feature words, and fresh `pi`/`pk`. It started listening before the iPhone's Bluetooth was enabled and waited for five minutes. USB remained disconnected.

The iPhone completed Bluetooth MFi authentication (`0xAA05`), received the `0x5703` Wi-Fi configuration responses, joined the Golf hotspot, showed its CarPlay symbol, and advertised `_carplay-ctrl._tcp`. No TCP request arrived at the Mac test receiver during the listening window. The head-unit radio probe remained running and reported no send rejection.

At this point the cause of the missing connection was unresolved. The stock and test receivers shared a device ID, and the earlier successful Mac counterprobe had used both a fresh ID and an explicit `/ctrl-int/1/connect` invitation. The iPhone sysdiagnose from G2a was analyzed next to separate receiver acceptance from session triggering.
