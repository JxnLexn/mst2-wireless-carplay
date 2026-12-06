# Phase C2b — check the SPP data path with another peer

- **Performed:** Mac pre-check on 19 November 2026; Xperia M2 test on 20 November 2026
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T
- **Result:** the Mac's RFCOMM channel request was rejected before the probe test; the Xperia received the probe's bytes and the probe received both Xperia test messages

[C2 v3](c2-v3-retry-and-trace.md) kept SPP connected to the iPhone and obtained module-side confirmations for outbound packets, but recorded no inbound SPP payload. C2b used another Bluetooth peer to check the probe's transmit and receive path. The Mac pre-check and Xperia run had separate approvals and different outcomes.

## Mac pre-check

After the iPhone was disconnected from the Golf's Bluetooth connection, the Mac queried the original wireless adapter's SDP records. The Golf advertised Serial Port UUID `0x1101` on RFCOMM channel 5. This showed that the probe's iAP2 service UUID was not retained across the head-unit restart; the original wireless adapter had restored the normal service record.

The paired Mac then tried to open channel 5 three ways while the original adapter was running. The base Bluetooth connection, authentication, encryption, and SDP exchange worked. The Golf answered RFCOMM parameter negotiation, then rejected the channel-5 `SABM` with `DM` after about 16 ms. No SPP authorization request reached the host service. A channel-2 hands-free request was also rejected in the Mac capture. The Mac could therefore not serve as the data-path peer for this test. The v3 probe was not armed for this Mac pre-check. A device-role restriction was a hypothesis, not a confirmed explanation.

The public [macOS peer source](../../../tools/spp-peer/spp_peer.swift) and [private-output builder](../../../tools/spp-peer/build.py) reproduce the peer tool's SDP and RFCOMM functions. Its visible text was translated into English. The historical connection outcome comes from the earlier vehicle and PacketLogger records; the public rebuild was compiled offline.

## Xperia M2 run

The Sony Xperia M2 ran Android 4.4.4. With the original wireless adapter, its paired RFCOMM connection to channel 5 opened in about 0.19 s and remained open for a 15-second no-payload pre-check, ending when the Xperia closed it. For the approved probe run, the P0254 module accepted the iAP2 UUID request with status `0`. Android's UUID lookup still returned a cached `0x1101` service record, so the Xperia opened channel 5 directly.

About 30 ms after the connection opened, the Xperia received the probe's six-byte iAP2 detection sequence `FF 55 02 00 EE 10`. The module reported `0x6200` status `0` and `0x6301` value `0` for that send. The Xperia then sent the 13-byte ASCII test message `WCP-AND-TEST\n` at 3 s and again at 10 s. The probe logged both messages unchanged as `RX #1` and `RX #2`, totaling 26 bytes, through HIF `0x6300`. The connection remained up for 60 s and ended when the Xperia closed it. A later head-unit restart selected the original adapter.

The [selected redacted event sequence](../../../evidence/phase-c/c2b-redacted.md) keeps the Mac failure and Xperia success separate. It excludes Bluetooth addresses, raw PacketLogger data, pairing keys, device names, and unrelated traffic.

## Interpretation

The probe's general SPP send and receive path worked with the Xperia on channel 5. The iPhone-specific reason for silence remained open: delivery to the iPhone, its interpretation of the service UUID and startup bytes, and the meaning of its reported profile ID `13` were still unresolved. The Xperia result also did not establish a wireless CarPlay session or an iPhone hotspot join.

The published [Android peer source](../../../tools/spp-android/src/de/wcp/spptest/Main.java) preserves the historical two-message behavior with English UI text. The [build script](../../../tools/spp-android/build.py) makes an Android 19 APK and a fresh local test signing key outside this repository. The public macOS and Android builds were checked offline; the historical vehicle measurements used their earlier private builds. [Build verification](../../../evidence/phase-c/c2b-offline-verification.md) is recorded separately.
