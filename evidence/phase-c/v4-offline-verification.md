# V4 — public offline reconstruction checks

These checks use the public source reconstructed from the historical V4 record. They are separate from the 21 November 2026 historical offline run and the 23 November vehicle run.

| Check | Result |
| --- | --- |
| `python3 tools/wcp-bt/test_bt4.py` | 33/33 synthetic host checks passed |
| Exact P0254 image build, `--mode probe-v4` | Built in a private output directory |
| Structural `verify_patch.py` check | Passed; four expected hook sites and no UUID-setting command |
| Original-byte comparison | Changes restricted to the ELF program header and four hook words |
| Prior `probe-v3` mode | Rebuilt and structurally verified after adding V4 |
| `make_install.py --probe-mode probe-v4` | Prepared an offline set from the exact stock `cpu.conf` plus verified V4 and restore artifacts |
| `test_run_sh.sh` | Passed one-boot selection and stock fallback checks |

The reconstruction produces a different executable hash from the historical private V4 copy. The OEM input, patched output, full simulator trace, and vehicle logs are excluded.
