# V6 — public offline reconstruction checks

These checks use the public reconstruction and are separate from the historical 23 November 2026 offline and vehicle runs.

| Check | Result |
| --- | --- |
| `python3 tools/wcp-bt/test_bt6.py` | 29/29 synthetic host checks passed |
| Exact P0254 image build, `--mode probe-v6` | Built in a private output directory |
| Structural `verify_patch.py` check | Four expected hooks; unchanged local UUID; one detection and one valid link SYN constant |
| Original-byte comparison | Changes restricted to the ELF program header and four hook words |
| Prior V4 and V5 host checks | 33/33 and 31/31 passed with V6 source present |
| `make_install.py --probe-mode probe-v6` | Prepared an offline set from exact stock `cpu.conf` plus V6 and restore artifacts |
| `test_run_sh.sh` | Passed one-boot selection and stock fallback checks |

The host test rejects premature or malformed SYN+ACK packets, checks the ACK bytes and checksums, and reports a failure if the probe transmits inside its receive callback. The OEM executable, generated patched copy, raw captures, and full simulator trace remain private.
