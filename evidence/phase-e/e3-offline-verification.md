# Phase E3 — bounded offline verification record

The historical vehicle artifact and later public reconstruction are separate builds. This record includes no IE bytes, generated code, OEM binary, module image, private address, or raw memory reply.

| Check | Historical private build | Public reconstruction |
| --- | --- | --- |
| Exact P0254 and UGZZF inputs | Matched | Matched locally |
| Pre-handler | Same 672-byte code as historical E2 | 672 bytes generated from synthetic IE fields; E2 logic test 39/39 |
| Patched WA structure | Structural verifier passed | 26 original bytes changed within the permitted program header and three hook words; verifier passed |
| Entry and restoration sequence | Reviewed and verified | 18-step table, original table value, one cached entry address, two fixed entry values, and six check times verified |
| Host simulator | 32/32 checks | 32/32 checks across 18 scenarios, including missing replies and restoration |
| One-boot gate | Passed | Dummy-executable gate test passed, including `adfe` and next-start stock |
| Private file set | Historical installer tests passed | Offline file-set assembly with `wa.adfe` passed |
| Passive IE counter | Historical packet report | Public aggregate parser passed synthetic pcap/pcapng tests and reproduced strict counts from the retained private capture |

The public source uses English logs and synthetic fields during verification, so its binary hash differs from the historical artifact. The public reconstruction was not run on the vehicle.
