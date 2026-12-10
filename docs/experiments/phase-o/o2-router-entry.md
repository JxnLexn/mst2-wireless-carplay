# Phase O2 — identify a router entry candidate

- **Analyzed:** 20 November 2026, offline against the `X101A_D408` module image
- **Question:** can the [O1 router request](o1-ap-template-path.md) be intercepted by changing one aligned word?
- **Vehicle action:** none in O2

The module scheduler dispatches messages to the `CSR_WIFI_ROUTER` task. Its handler selects a table by message class. The class `0x0401` (`CsrWifiRouterCtrl`) uses a 31-entry table in RAM at `0x1c1243ec`; the reset code copies that table from Flash. Type 1 (`HipReq`) has its entry at `0x1c1243f0`, whose original value is the RAM handler `0x1c11d3d8`.

The handler uses the message's recorded lengths and pointers to create the buffers passed downstream, then frees the message's heap copies. This supports an insertion design in which a temporary handler changes the template copies before the original handler runs. The offline review found the router loading this table on dispatch and found no other writer to the entry.

The previously identified `adf4` command decodes an aligned address and a 32-bit value and performs a single `mov.l` write. That made this table entry a candidate for a one-command redirect. **At O2, the command's write behavior and the candidate entry had only been analyzed offline.** The earlier [D2 probe](../phase-d/d2-d3-read-result.md) used `adf0` reads and supplied no write result.

## Why this entry was selected

Changing a function's first instructions would require a multiword change while module tasks continued running. A table entry holds the dispatch target in one aligned word. The original handler address can be retained as a return target for the proposed temporary path.

The immediate next check was a read-only comparison of the table and original handler with the image, followed by observation of candidate RAM. The proposal still depended on finding suitable memory and handling the module's caches in O3/O4. The packed signal's DATAREF length behavior also remained to be checked before any implementation could be considered complete.

These are static findings for one module image, recorded before the [planned E0 read stage](o0-volatile-ie-plan.md). No dispatch entry was changed in O2.
