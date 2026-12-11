# Phase S SAL integration prototype

Historical source snapshot from 5 December 2026. This is the first offline build of the SAL-side library. It has **not** been run on the vehicle at this stage. Its `A_A` hook address reflects the then-current interpretation of a finalization callback; later analysis found that `0x187164` is the failure callback. This snapshot is for reproducing the historical host/QEMU work, not for installation on a head unit. Consult later phase reports before using any vehicle-facing code.

The library interposes `accept` and `close` in `sal.main`. For a wireless control connection it reports HMI `Connected`, waits up to two seconds for the HMI start hook, then lets the original receiver process the connection. A guard initializes the missing iAP2 service object before `carPlayCreated`; a worker handles abandoned connections. The configuration switches are `patch`, `sal`, and optional `started`. With no configuration file, these switches are off. Device IDs and any runtime logs belong in a private location outside this repository.

| Path | Role |
| --- | --- |
| `wcp_s.h`, `wcp_s.c` | Portable session state machine, configuration, and fallback worker. |
| `wcp_qnx.c` | P0254T-specific byte checks, three prototype hooks, and QNX interposition. |
| `test_wcp_s.c` | T1 host simulation with synthetic states. |
| `verify_wcp_s.py` | T4 source/binary address, instruction, ELF, and import checks against user-supplied originals. |
| `qemu/` | T2/T3 guest simulation and byte-mismatch check; QNX files are supplied by the user. |

From the repository root:

```sh
sh tools/wcp-sal/build.sh host
./tools/wcp-sal/build/host/test_wcp_s
sh tools/wcp-sal/build.sh qnx
python3 tools/wcp-sal/verify_wcp_s.py --sal /path/to/your/original/tsd.mibstd2.sal.main --sdp /path/to/your/target/qnx6/armle-v7/lib
```

The host build uses ThreadSanitizer. Its test fixture has unsynchronized counters and may emit fixture race warnings even when 50/50 assertions pass; these warnings are not evidence of a race in the QNX path. The historical T2 guest used a private copy of `io-pkt-v4` with `cache_init` patched for QEMU's `startup-virt` environment. That change was confined to the guest fixture. To reproduce T2/T3, provide your own QNX SDP and boot files, set `SDPROOT`, `BOOT`, and `UBOOT`, then run `tools/wcp-sal/qemu/run_t2.sh`. The script expects a locally built `wcp-qnx-mkifs:local` Docker image and saves all guest files outside the repository.

The [historical Phase S build report](../../../docs/experiments/phase-s/s-offline-library-build.md) distinguishes host, QEMU, and vehicle evidence.

The [one-boot SAL selector](install/run.sh) and [offline generator](make_install.py) are published separately from the historical live-vehicle orchestration script. Run `sh tools/wcp-sal/test_run_sh.sh` from the repository root for the 12-case selector test. The generator requires `--cpu-conf`, `--library`, and a new private `--output` directory. See the [gate report](../../../docs/experiments/phase-s/s-install-gate-offline.md).
