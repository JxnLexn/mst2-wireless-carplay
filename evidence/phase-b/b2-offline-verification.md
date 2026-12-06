# Phase B2 — selected offline verification

The historical B2 result was recorded on 19 November 2026. A separate public reconstruction was built and checked on 6 December 2026. No proprietary executable, linked extension, patched copy, local path, device address, or packet payload is included here.

| Check | Historical B2 record | Public reconstruction |
| --- | --- | --- |
| Compiler | clang 22.1.8 | clang 23.1.7 |
| `probe` extension | 2,957 bytes | 2,802 bytes |
| `restore` extension | 1,338 bytes | 1,326 bytes |
| Hook sites | `0x167de0`, `0x1679d4` | same two sites |
| Changed original-file bytes | 23, within the reused header and two hook words | 23, same boundary |
| QNX note | preserved | preserved |
| HIF data schema | P0254 `17, 13 data` | P0254 `17, 13 data` |

The read-only public verifier reported the following for **each** reconstructed mode:

```text
Original SHA-256: match
Program headers: one GNU note reused; QNX note preserved
Original-byte changes: 23, limited to header and two hooks
Extension calls: inside extension or B1 profile
HIF schema: P0254 type codes
Overall: pass
```

The different extension sizes and output hashes are expected because the published source is a B2 reconstruction compiled with a later clang version. The historical binary hashes are retained in the private research record and are not presented as hashes of the public reconstruction.
