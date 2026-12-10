# Phase E2 — bounded offline verification record

The historical private build and the later public reconstruction are separate artifacts. No generated IE, firmware image, expected-byte header, raw memory response, or device address is included here.

| Check | Historical private build | Public reconstruction |
| --- | --- | --- |
| P0254 executable and UGZZF image | Exact inputs matched | Exact locally held inputs matched |
| Pre-handler length and assembly | 672 bytes; 39/39 tests | 672 bytes with synthetic IE; 39/39 tests |
| WA extension and hooks | Structural verification passed | Exact-image build and two-hook structural verification passed |
| Fixed sequence and target | Verified | 15 steps, 168 sequential words in `0x3c126000`–`0x3c12629f` verified in extension |
| Module reply and error cases | 26/26 simulator checks | 26/26 simulator checks |
| One-boot gate | Passed | Dummy-executable gate test passed, including `adfc` and next-start stock |
| Private file-set | Historical installer tests passed | Offline file-set assembly can include `wa.adfc` |

The public source uses synthetic values in its tests and caller-supplied values for an actual private build. Its compiled hash differs from the historical vehicle artifact. The public checks are offline and do not claim a second vehicle run.
