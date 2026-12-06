# Phase C0–C1 — original-state checks and inactive start gate

- **Performed:** 19 November 2026
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T
- **Result:** C0 confirmed the expected original files; C1 installed an inactive, one-boot selection gate and the original wireless adapter ran after restart

[Phase B2](../phase-b/b2-bluetooth-prototype.md) produced offline Bluetooth probe and restore copies. Phase C began by checking the vehicle's starting state and preparing a controlled way to run one copy for a single start. C0 was read-only. C1 changed one service command in `cpu.conf` after separate user approval; the probe was not armed in C1.

## Start and recovery design

The service supervisor reads `/tsd/etc/system/cpu.conf` during startup. The chosen design left `/tsd/bin/system/startup` intact and replaced only the `iMX6.WLAdapter` command line in `cpu.conf`:

```text
stock: command /tsd/bin/wirelessadapter/tsd.mibstd2.system.wirelessadapter.main -control=tsd.wirelessadapter.control
gate:  command /bin/sh /tsd/var/wcp-bt/run.sh -control=tsd.wirelessadapter.control
```

The [start gate](../../../tools/wcp-bt/install/run.sh) selects the original executable by default. A regular `armed` file may name `probe` or `restore`; the gate removes that file before starting the selected copy. A later supervisor start or vehicle restart therefore selects the original executable. The gate rejects symlinked permits, symlinked copies, unavailable copies, and unknown names by selecting the original. `WCP_DRY=1` reports its decision without consuming the permit or starting a program.

The offline recovery analysis found an independent emergency update image but no confirmed way to enter it manually after a faulty startup script. That finding drove the choice to keep `startup` intact. A damaged `cpu.conf` could also prevent supervisor startup, so C1 used a checked backup, a verified upload, and an atomic rename before the restart. The exact behavior remains specific to this P0254 unit.

## C0: read-only vehicle check

C0 confirmed that the on-device `cpu.conf` and wireless adapter executable matched the recorded original hashes, the root filesystem was writable, `/bin/sh` was present, and `/tsd/var` had approximately 3.3 GB free. The original `cpu.conf` had mode `777` on this unit. The first free-space parser expected a header from QNX `df`; the actual output had none. The parser and its offline fixture were corrected before relying on that check.

## C1: inactive gate

After user approval, the historical runner uploaded the gate and the probe/restore copies, read the uploads back, and checked their hashes. It backed up `cpu.conf`, then uploaded a version with only the wireless adapter command line changed. The new configuration was 26,568 bytes with SHA-256 `77418008c981b3f9ce6d392cf138002a88e60682a85e00e0b8cac22cfdd814bb`; the original file mode was retained. A dry run on the head unit selected the original executable.

After a button-triggered restart, the wireless adapter process ran from its original path. The `armed` and `started` files were absent, and Wi-Fi and Telnet worked. The user confirmed normal Bluetooth hands-free operation and wired CarPlay. Telnet had to be enabled again through the Toolbox after the restart. The [redacted C0–C1 result](../../../evidence/phase-c/c0-c1-redacted.md) records these observations without raw service output or device identifiers.

## Public offline reproduction

The published [offline generator](../../../tools/wcp-bt/make_install.py) accepts a reader-supplied original `cpu.conf` and the [B2](../phase-b/b2-bluetooth-prototype.md) build output. It reproduces the one-line configuration change and checks the input hashes before writing private output. On the recorded original file it produced the same `cpu.conf.wcp` hash as C1. The published B2 source is a later reconstruction, so its generated probe/restore binaries have different hashes from the historical C1 uploads. The English comments in the public gate likewise change its file hash while leaving the tested selection logic intact.

The [host gate test](../../../tools/wcp-bt/test_run_sh.sh) exercises 11 scenarios with dummy executables; all passed. These offline tools make no vehicle connection. The historical vehicle runner contains later-phase operations and device-specific access settings, so it is not part of this publication step.

C1 established a functioning inactive start path. The next vehicle experiment, C2, tested what happened when the Bluetooth probe ran for one boot.
