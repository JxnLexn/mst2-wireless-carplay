# Phase E1 preparation — one-word RAM write and restoration

- **Prepared:** 20 November 2026, following the [E0 read result](e0-vehicle-result.md)
- **Question:** does module command `adf4` change exactly one 32-bit word, with the expected byte order and readback?
- **Vehicle action at this stage:** none

E0 supported the candidate RAM window and confirmed the uncached alias for reading. Disassembly of `adf4` showed an address and value, both 32-bit big-endian, followed by one aligned `mov.l` write. The expected reply was `0xadf4` with a two-byte status. E1 was designed to check that behavior on a single word while keeping the router's dispatch entry untouched.

## Fixed request sequence

The [source](../../../tools/wcp-bt/wcp_adfw.c) has one hard-coded write target: `0x3c126000`, the uncached alias of the first word in E0's observed candidate code area. It accepts no address or value from network traffic. It sends at most 12 requests, three of them writes:

| Steps | Action | Required observation |
| --- | --- | --- |
| 1–2 | Read cached dispatcher and its uncached alias | Both match the image before any write |
| 3 | Read 256 bytes at the target | Save the window and original first word; stop if that word already equals either test pattern |
| 4–5 | Write pattern A `0xc35a3ca5`, then read all 256 bytes | First word has A in big-endian order; remaining 252 bytes match the saved window |
| 6–7 | Write complementary pattern B `0x3ca5c35a`, then read all 256 bytes | First word has B; remaining bytes still match |
| 8–9 | Write the saved original word, then read all 256 bytes | Entire window matches the baseline |
| 10 | Read the router table | It matches the image source |
| 11–12 | After at least 300 seconds, read the target window and router table again | Both still match their expected state |

The first round starts after AP-start response `0xa503`. Only one request is outstanding at a time; the probe does not retry. A mismatch, `0xa0fe`, nonzero write status, wrong reply length, or observed ten-second timeout stops further requests. If an error happens before step 8, the probe does **not** attempt another write to restore the word: the module's actual state may then need diagnosis. At the E1 planning point, whether an MIB restart resets module RAM was still unverified.

## Offline checks

The historical private build passed its structural verifier, start-gate test, and 32/32 host-simulator checks. The public reconstruction uses English logging and has a different binary hash. It was built from exact locally held inputs, verified for the planned write target and sequence, and passed 32/32 simulator checks. Scenarios included an ineffective write, reversed byte order, an unintended neighboring-byte change, nonzero status, module error, lost reply, wrong length, mirror mismatch, initial-word collision, changed router table, and no AP start. The [bounded verification record](../../../evidence/phase-e/e1-offline-verification.md) lists the evidence without firmware bytes.

The [public build instructions](../../../tools/README.md) require a user-supplied exact P0254 wireless-adapter executable and `X101A_D408` image. The image-derived expected bytes and patched executable are created only in private output. A vehicle installation or one-boot selection is a later, separately approved stage.
