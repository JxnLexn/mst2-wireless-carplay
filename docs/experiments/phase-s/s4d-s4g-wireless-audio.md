# S4d–S4g: wireless audio through the Mac relay

**Performed:** 11 December 2026. **Evidence:** user checks at the Golf, relay and SAL logs, iOS sysdiagnoses, offline receiver analysis, and focused host tests. **Transport:** the iPhone used the Golf Wi-Fi; the Mac still invited it and translated the media stream.

## S4d/e: find an accepted audio description

Three receiver `/info` variants still produced picture and controls, but no audio stream. Adding an `audioType` to the stock PCM/ALAC entries left iOS's telephony-format error unchanged. AAC-ELD entries cleared that error and exposed a new default-audio error. Adding AAC-LC for the remaining roles cleared the per-role errors, but iOS then rejected the combined stream format. These comparisons narrowed H14: in the tested wireless path, iOS required compressed formats for the relevant audio roles. The S4e transcoder had not yet received media packets at this stage.

## S4f: first wireless sound and pacing work

A compact `wl` description advertised AAC-ELD for types 100/101 and AAC-LC for type 102. iOS created its first wireless audio `SETUP` for music: AAC-LC, stereo, 48 kHz. The relay presented this to the existing MIB receiver as PCM. Its first attempts exposed two control-path errors: type-102 `TEARDOWN` had to be translated to type 100, and the reply needed a receiver control port. After both corrections, music played over the Golf speakers for the first time in a fully wireless iPhone session. It stuttered heavily.

Offline analysis found that the stock receiver's roughly 367 ms audio jitter buffer could fill while iOS requested much greater type-102 latency. Follow-up runs tried lower advertised MIB latency, paced output, timestamp ordering, and a small deliberate drain. The first changes reduced overflows but left underflows. A timed jitter buffer greatly reduced rebuffering in a short run; a later run deteriorated again after a rebuffer with data still in the queue. With ordering and the Mac's AWDL interface disabled, the user reported better sound, while occasional underflows remained. These observations distinguish buffer behavior from the separate iPhone–Mac–MIB radio path. The exact cause of the remaining packet gaps was not isolated.

## S4g: combine WMM with the Bluetooth probe

The one-boot wireless-adapter build combined the established V7c-1 handoff with WMM. Its first vehicle run showed WMM enabled at AP start, Bluetooth handoff, hotspot join, pairing, picture and music. Two short relay runs still had occasional audio rebuffering; the user found the second, with a lower drain rate, noticeably better. The result does not isolate a WMM benefit: pacing, drain, AWDL state and radio conditions also differed. The next step was to remove the Mac from discovery and audio handling.

The relay's focused offline checks reached 120/120 after the ordering change. Vehicle checks established the audio path and its remaining glitches; they did not establish long-term audio reliability. The [S5a report](s5a-direct-mib-receiver.md) follows the move to MIB-side pairing and translation.

Selected redacted event summaries are [here](../../../evidence/phase-s/s4d-s6u-redacted.md).
