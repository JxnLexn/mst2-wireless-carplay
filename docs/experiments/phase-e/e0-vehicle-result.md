# Phase E0c–E0d — module reads and return to stock

- **Performed:** 20 November 2026, following the [E0 preparation](e0-read-probe-preparation.md)
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T, UGZZF `X101A_D408`
- **Result:** 67 planned `adf0` reads completed in three rounds; a later restart selected the original wireless adapter

E0a first confirmed that the original wireless adapter was running with no armed selection. After separate approval for E0b, the historical private runner staged `wa.adf2` and a gate that recognized it, verified hashes and shell syntax, and checked that an unarmed start still selected stock. E0c was separately approved: the user selected `adf2` for one boot and restarted the head unit. The [redacted event record](../../../evidence/phase-e/e0-vehicle-redacted.md) preserves the read counts and outcomes without memory bytes.

## Read sequence and function checks

The probe registered and waited for AP-start response `0xa503`. Round 1 completed 25 reads in approximately three seconds. Rounds 2 and 3 began about five and fifteen minutes after round 1 and completed 21 reads each. The 67 requests finished without a reported `0xa0fe`, wrong reply length, or observed timeout.

Between the first two rounds, the user made a hands-free call and started wired CarPlay. The user reported normal hands-free, CarPlay, and hotspot operation during this boot. Those are function checks alongside the read test; they do not prove every radio workload safe.

## What the reads established

- **O4, read alias:** the cached dispatcher at `0x1c110178` and its uncached alias at `0x3c110178` matched the expected image bytes. This confirmed the alias for reading in this session.
- **O2, router entry:** the 124-byte table starting at `0x1c1243ec`, including the `HipReq` entry at `0x1c1243f0`, matched its image source in all three rounds. The original handler window matched too. The observed table stayed unchanged for the fifteen-minute test.
- **O3, candidate RAM:** all 20 sampled candidate and boot-stack windows kept their round-1 bytes through rounds 2 and 3, including the intervening call and wired CarPlay use. This supports the proposed window for the tested workloads and duration. It does not establish that the range is never used.

The window contents looked irregular rather than cleared. The offline reset analysis had already shown that this SDRAM window is not zeroed at startup. E0 did not determine whether an MIB restart resets module RAM; a later stage investigated that question. E0 sent no memory-write command and did not insert an Apple IE.

## E0d return

The user restarted the MIB again. The subsequent status check showed the wireless adapter running from its original executable path and no armed selection. The staged `wa.adf2` copy remained inactive. The vehicle run used the earlier private build; the public English-language reconstruction has different binary hashes and was verified separately in the [offline preparation](e0-read-probe-preparation.md).
