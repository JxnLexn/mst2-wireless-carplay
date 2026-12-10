# Phase E1c–E1d — one-word write result and return to stock

- **Performed:** 20 November 2026, following the [E1 offline preparation](e1-write-probe-preparation.md)
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T, UGZZF `X101A_D408`
- **Result:** `adf4` changed one aligned RAM word through its uncached alias; the original word was restored and the next boot selected the original wireless adapter

E1a read back the running state: original wireless adapter from its stock path and no armed selection. After separate approval, E1b staged the historical `wa.adfw` copy and updated start gate, checked hashes and shell syntax, and confirmed the unarmed decision remained stock. E1c was then approved for one boot. The user armed `adfw`, performed the MIB restart, and confirmed that the probe copy ran. The [redacted event record](../../../evidence/phase-e/e1-vehicle-redacted.md) captures the outcome without any original RAM bytes.

## The observed sequence

The initial cached and uncached dispatcher reads matched the image, allowing the probe to continue. It saved the 256-byte candidate window at `0x3c126000`. Three `adf4` requests then wrote pattern A `0xc35a3ca5`, complementary pattern B `0x3ca5c35a`, and finally the original first word. Each write received an `0xadf4` response with status 0. The full-window read immediately after each write showed the expected first-word value and unchanged neighboring bytes. After restoration, the window matched its saved baseline.

The router table still matched the image. About 300 seconds later, the repeated window and table reads matched again. The run ended after **12 requests, including three writes**, with no reported module error, bad reply length, or observed timeout. The user reported normal hotspot, Bluetooth hands-free, and wired CarPlay operation during this boot.

For this target and run, E1 confirms that `adf4` performed a single 32-bit big-endian write through the uncached alias, the read path saw the new value immediately, and the saved value could be written back. The tested neighboring bytes and the router table remained unchanged. This establishes O5 for the tested address and sequence; it does not by itself establish the safety of a later executable hook.

## New reset question, O8

The candidate window's **entire 256-byte baseline** before E1 was identical to its E0 baseline, although the MIB had been restarted between the two runs. That observation left open whether the MIB restart had actually restarted the UGZZF module and reinitialized its code and router table. E1 restored the original word before ending, so it left no test pattern behind. Before a later code-in-RAM or dispatch-hook stage, the project added a read-only module-uptime investigation to settle O8.

For E1d the user restarted the MIB once more. The subsequent status check showed the original wireless adapter running from its stock path, with no armed selection; `wa.adfw` remained staged but inactive. That confirms the host-side one-boot selection. The module-RAM reset behavior remained an open question at this point in the historical sequence.

The vehicle used the original private build. The public English-language reconstruction has a different binary hash and was checked offline as described in the [preparation report](e1-write-probe-preparation.md).
