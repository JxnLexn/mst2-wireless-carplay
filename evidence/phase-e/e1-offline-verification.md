# Phase E1 — bounded offline verification record

This table separates the 20 November 2026 historical private build from the later public reconstruction. It contains no generated header, firmware bytes, raw memory response, or device identifier.

| Check | Historical private build | Public reconstruction |
| --- | --- | --- |
| Exact P0254 and UGZZF inputs | Matched | Matched |
| Patched executable and two intended hooks | Structural verifier passed | Structural verifier passed; 23 original bytes differed within the permitted program header and hooks |
| Fixed target and step list | Verifier passed | Verifier passed |
| Read and write HIF schemas | Verified | Verified |
| Normal sequence, saved-word restoration, and second-round checks | Host simulator passed | Host simulator passed |
| Error scenarios and stop behavior | Host simulator passed | Host simulator passed |
| Host test total | 32/32 | 32/32 |
| One-boot `adfw` gate and next-start stock selection | Passed | Passed |
| Private file-set assembly with `adfw` | Historical installer tests passed | Offline file-set artifact selection passed |

The historical vehicle run used its private artifact. The public reconstruction's English logs change its binary hash; its simulator result is an offline check, not a second vehicle run.
