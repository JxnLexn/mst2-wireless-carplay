# Phase E3 preparation — route AP templates through the volatile pre-handler

- **Prepared:** 21 November 2026, following the [E2 RAM write result](e2c-e2d-result.md)
- **Question:** does the 672-byte pre-handler append the Apple IE to the Golf hotspot's beacons and probe responses when the module's `HipReq` router entry points to it?
- **Vehicle action at this stage:** none

E2 established that the whole pre-handler could be written and read back in module RAM. E3 added a controlled entry point. The [E3 WA extension](../../../tools/wcp-bt/wcp_adfe.c) uses the two earlier HIF hooks plus a third hook at the final EDCA `memcpy` in `WlanEngine::NmeApStartReq` (`0x155814`). The stock AP-start request is queued after this copy. The hook copies the same eight bytes as the stock call and, only after the preparation has finished, queues one `adf4` write to the router entry before the AP-start message `0xa503`. A compare-and-swap transfers the ready state between the HIF receive path and the AP-start hook.

## Bounded sequence

| Stage | Requests | Condition |
| --- | --- | --- |
| Preparation | Three image checks, three baseline reads, 168 code writes, three readbacks, one table read: **178 requests** | Dispatcher and router table match the image; all code bytes and trailing baseline match |
| Entry | One `adf4` write: `0x1c1243f0 := 0x3c126000` | AP start occurs after preparation; reply status zero |
| Live checks | Four reads at each of 0, 60, 300, 900, 1,800, and 3,600 seconds | Table still points to the code; code bytes and six counters remain consistent |
| Conditional restoration | One `adf4` write: `0x1c1243f0 := 0x1c11d3d8`, then table read | Used only after a detected live mismatch |

The normal full schedule is **203 requests, including 169 writes**. The first AP start before or during preparation leaves the original entry in place for that boot. A repeated AP start queues no further entry write. Nonzero status, malformed reply, module error, or observed ten-second timeout stops further requests. If an entry write lacks confirmation, its state is unknown until checked or the MIB is restarted. The historical O8 result supports a long-press restart restoring the module's Flash-backed router table; it did not test every possible reset path.

The pre-handler remains the one introduced in [E2](e2-offline-preparation.md). It checks each eligible frame, allocates a larger buffer, appends the 71-byte IE, updates pointers and lengths, and continues into the original handler. The device-specific Bluetooth address and display fields enter through a private JSON file at build time. The public repository contains no generated code, patched WA binary, or raw module image.

## Offline verification

The historical private artifact passed its structural checks and 32/32 host-simulator checks. The public English reconstruction has a different hash and was independently built from exact locally held P0254 and UGZZF inputs with synthetic IE fields. Its verifier confirms three hooks, the 18-step table, fixed code and entry addresses, image-derived expectations, counter offset, and the six live-check times. The 32 host checks cover the normal schedule, AP-start ordering, changed memory, missing replies, and conditional restoration. The [verification record](../../../evidence/phase-e/e3-offline-verification.md) keeps the historical and reconstructed evidence separate. None of these offline checks prove that the real radio module will execute the pre-handler correctly.
