# V5 — public offline reconstruction checks

These checks use the public source reconstructed from the historical V5 record. They are separate from the 23 November 2026 vehicle run.

| Check | Result |
| --- | --- |
| `python3 tools/wcp-bt/test_bt5.py` | 31/31 synthetic host checks passed, including detection echo stopping the pending link SYN |
| Exact P0254 image build, `--mode probe-v5` | Built in a private output directory |
| Structural `verify_patch.py` check | Passed; four expected hook sites and no UUID-setting command |
| Original-byte comparison | Changes restricted to the ELF program header and four hook words |
| `wcp_connect` machine code | A `function=0x400` compare and one stock `ConnectDevice` call site observed |
| Prior `probe-v4` mode | Rebuilt and structurally verified after adding V5 |
| `make_install.py --probe-mode probe-v5` | Prepared an offline set from exact stock `cpu.conf` plus V5 and restore artifacts |

The reconstruction produces a different executable hash from the historical V5 copy. The OEM input, patched output, full simulator trace, and vehicle logs are excluded.
