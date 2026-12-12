# H14: wireless audio diagnosis and offline preparation

**Prepared:** 10 December 2026 after [S4b](s4b-wireless-picture.md). **Evidence:** iOS sysdiagnose, offline receiver analysis, Mac-relay tests, and an ARM/QNX build check. **Vehicle status:** the proposed S4d and S4e audio experiments had not been run by this cutoff.

The S4b iOS diagnostic recorded an audio-format creation error for telephony immediately after the MIB's `/info` response. The iPhone therefore never sent an audio stream setup in that wireless session. The MIB's response lists two audio-format entries without an `audioType`; the error did not appear in the USB-path sessions using the same response. The first question is whether adding explicit entries for each audio role is enough, or whether iOS also requires a compressed telephony format such as AAC-ELD. The latter remains a hypothesis.

## S4d: compare `/info` descriptions

The Mac relay gained an offline-tested response rewrite with three diagnostic variants: `typed` adds role-specific entries using the MIB's existing PCM/ALAC formats; `eld` additionally advertises AAC-ELD for telephony and speech recognition; `opus` tests the corresponding Opus possibility. It also records the audio role and chosen format if iOS sends an audio setup. Host `test_ap_proxy.py` passed 64/64 after this change. Those tests prove response construction, not iOS acceptance or sound on the MIB. The plan begins with `typed` to determine whether the format description alone explains S4b.

## S4e: translate AAC if the diagnosis requires it

A conditional Mac-relay variant was prepared to convert AAC to PCM for the stock receiver and PCM microphone input back to AAC-ELD. It used the Mac's AudioToolbox, not MIB firmware changes. Synthetic audio tests and relay tests passed 84/84, including media and microphone paths. The test did not establish the iPhone's chosen packetization, whether the receiver accepts the translated packets, or in-car latency. S4e remains conditional on the S4d result.

For a future MIB-only implementation, static analysis found that the installed AAC decoder supports AAC-LC/SBR but not ELD and exposes no ELD encoder. An external AAC implementation was therefore evaluated **offline only**. A small C wrapper passed 52/52 host checks against AudioToolbox and produced an approximately 1.25 MB ARM/QNX test library with imports limited to the MIB libc. The external source was not added to this public repository; its licensing and patent terms remain separate. The later 11 December ARM-emulator tests and integration work lie outside this 10 December record.

**Open at this cutoff:** S4d must show which `/info` description iOS accepts and which audio format it chooses. Only then can a vehicle audio path or a codec requirement be concluded.

The subsequent [S4d–S4g vehicle record](s4d-s4g-wireless-audio.md) covers the 11 December results.
