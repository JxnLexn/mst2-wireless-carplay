# U0/U1 and S3b: revised SAL hooks on the vehicle

**Performed:** 10 December 2026. **Evidence:** staged update checks, three wired CarPlay sessions, SAL/system logs, and post-restart checks. **Scope:** Part S hooks only; wireless session support remained disabled.

U0 checked that the original SAL was running with no active one-boot marker. Under the user's approval, U1 replaced the inactive Part S library, staged the combined Part S/Part P library for later work, and updated the selector. The new selector passed a syntax check and selected the original process in dry mode. The running SAL and service configuration were not changed during U1.

S3b then armed the revised Part S for one boot. Its startup check confirmed the expected original bytes and four hooks: `R`, `G`, the corrected normal-completion hook `A`, and the separate failed-session hook `F`. Each of three wired CarPlay sessions produced `R`, then `G` with the original USB iAP2 service present, then `A` at normal finalization. Each returned to `Idle`. `F` did not fire, as expected for a successful session. A Bluetooth call and navigation worked during the test boot; the process stayed running.

After a button restart, the one-boot marker had been consumed and the original SAL ran again. Wired CarPlay, calling, media, and navigation were reported normal. This vehicle result confirmed the [S3 teardown correction](s0-s3-vehicle-validation.md) and supported moving to S4. It did **not** test Part P pairing or a wireless session.

The selected redacted event sequence is [here](../../../evidence/phase-s/s3b-s4b-redacted.md). Full logs and the staged binaries remain private.
