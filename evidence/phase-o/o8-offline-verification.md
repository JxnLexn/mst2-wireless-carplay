# Phase O8 — bounded offline verification record

The historical private build and the later public reconstruction were verified separately. This summary excludes firmware bytes, raw time-block contents, private device identifiers, and patched executables.

| Check | Historical private build | Public reconstruction |
| --- | --- | --- |
| Exact P0254 and UGZZF inputs | Matched | Matched |
| Two-hook patched executable | Structural verifier passed | Structural verifier passed; 23 original bytes differed within the permitted program header and hooks |
| Five-entry read list and image-derived dispatcher expectation | Verifier passed | Verifier passed |
| Only `adf0` and cached addresses | Verified | Verified |
| Clock rate, elapsed-time deltas, round timing, and high-word rollover | Host simulator passed | Host simulator passed |
| Dispatcher mismatch, module error, timeout, bad length, and no AP start | Host simulator passed | Host simulator passed |
| Host test total | 21/21 | 21/21 |
| One-boot `adft` gate and next-start stock selection | Passed | Passed |
| Private file-set assembly with `adft` | Historical installer tests passed | Offline file-set artifact selection passed |

The public source has English logs, so its binary hash differs from the private historical vehicle copy. The simulator validates probe logic offline; the vehicle result is recorded in later phase documents.
