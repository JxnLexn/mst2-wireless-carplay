# Phase S0–S3: first SAL integration on the vehicle

**Performed:** 6 December 2026. **Evidence:** staged vehicle checks, SAL logs, a read-only system log, and offline disassembly. **Scope:** Part S only; pairing and media translation remained outside the MIB library.

## S0: read-only baseline

The installed `sal.main` and the MIB's `libc.so.3` matched the copies used by the offline build and import checks. The SAL ran from its original path. Without a USB iPhone, the iAP2 endpoint was absent; it appeared when wired CarPlay started. The first attempt to retrieve the libc through FTP returned zero bytes despite a correct reported size. A second, read-only transfer through Telnet supplied the valid comparison. That transfer issue was a measurement error, not evidence of a different libc.

## S1: inactive start selector

The SAL selector and Part S library were staged in a dedicated directory, read back, and checked. The updated service configuration retained the existing wireless-adapter selector. With no one-boot `armed` marker, a dry run and the subsequent button restart selected the original SAL. The user checked hotspot, Bluetooth calling, wired CarPlay, media, and navigation; these worked normally. The existing rollback restores the backed-up service configuration.

## S2: load without patching

For one boot, `LD_PRELOAD` loaded Part S into `sal.main`. The library verified its expected original instruction bytes at the planned hook sites and reported `patch=0`, `sal=0`, `started=0`. Wired CarPlay worked in that boot. A later button restart selected the original process again. The first status read had occurred before SAL finished starting, so it was repeated after the infotainment system was ready.

## S3: runtime patch and a corrected teardown target

The next one-boot test applied three process-local hooks to the running SAL. Two wired CarPlay sessions produced the expected entry and creation observations (`R` and `G`), and the original iAP2 service was present on the USB path. The unit did not crash, and a Bluetooth call and navigation worked. The planned completion hook `A` did not fire in either session even though both sessions ended normally and the manager returned to `Idle`.

Offline tracing resolved the discrepancy: `0x187164` is the **failed-session** handler, while normal `carPlaySessionFinalized` reaches `0x187358`. Part S moved `A` to the normal path and added a separate failure hook `F` at the former address. This was an important correction before trying a wireless session: otherwise the cleanup and HMI `Disconnected` message could be missed. The revised hooks were checked in host, static, and QNX guest tests. The S3 vehicle run itself remained a partial result; the revised hook was validated later in [S3b](s3b-vehicle-validation.md).

**Evidence boundary:** the published [first library snapshot](s-offline-library-build.md) retains the earlier A-hook address. The later vehicle library and original system logs remain private. Selected redacted events are in [the Phase S evidence](../../../evidence/phase-s/s0-s3-redacted.md).
