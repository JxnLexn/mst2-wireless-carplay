# V7a offline verification

This record distinguishes the historical checks from a new public-source reproduction. Generated executable bytes and the installed configuration remain private.

| Check | Historical preparation | Public-source reconstruction |
| --- | --- | --- |
| Synthetic iAP2 host checks | 120/120 | 120/120 |
| Structural patch check | Passed on the historical build | Passed on the locally rebuilt copy |
| Original image changes | Program header and four selected hooks | 29 changed original bytes, limited to program header and four hooks |
| Link packet and `0x1D01` decode | Synthetic fixture | Synthetic fixture; 210-byte control message |
| Vehicle response | Pending at this stage | No vehicle run from the public reconstruction |

The historical vehicle artifact had a different hash. The current public reproduction used a privately supplied P0254T executable and the pinned MIB STD2 WirelessBridge tooling. Its generated executable was kept outside Git. This page records the check outcomes without publishing the executable, configuration values, Bluetooth address, or raw iAP2 payloads.
