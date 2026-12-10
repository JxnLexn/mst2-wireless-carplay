# Phase E0 — bounded offline verification record

The 20 November 2026 private build and the later public reconstruction were verified separately. This file is a summary of checks; it contains no firmware bytes, raw module responses, device identifiers, or generated artifacts.

| Check | Historical private build | Public reconstruction |
| --- | --- | --- |
| Exact P0254 wireless-adapter input and `X101A_D408` module image | Matched expected inputs | Matched expected inputs |
| Two-hook patched executable | Structural verifier passed | Structural verifier passed; 23 original bytes differed within the allowed header and hooks |
| L2 list, image-derived expectations, uncached candidate addresses | Verifier passed | Verifier passed |
| Host simulator: normal 67-read run, 20 stable windows, timing | Passed | Passed |
| Host simulator: changed byte, mirror mismatch, module error, timeout, bad length, no AP start | Passed | Passed |
| Host test total | 28/28 | 28/28 |
| Start gate with `adf2` and next-start stock selection | Passed | Passed |

The public host test uses the user-supplied exact image internally. Its stdout reports only case results. The historical vehicle copy and this English-language public reconstruction have different hashes; the vehicle observations belong to the separate E0 result report.
