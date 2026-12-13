# D0–D5: persistent-operation plan and offline start gates

**Prepared:** 11 December 2026. **Evidence:** a written staged plan and shell/script simulations. **Vehicle status at this cutoff:** no persistent start was enabled or tested. S6a/S6u still used one-boot selection of the modified wireless adapter and SAL library.

The one-boot arrangement selected the original services on the next restart. Persistent use needs a different failure boundary. The D0–D5 plan proposed a shared state for the wireless-adapter and SAL start gates: both select their modified copies together, and both select the originals when the installation is incomplete, disabled or locked after repeated failed starts. A 60-second watcher marks a running service stable. Two early failed starts in succession lock out the modified pair. The existing factory service supervisor remains a separate recovery layer; later crashes and ordinary sleep/wake behavior still need vehicle evidence.

The plan also separates a persistent configuration from one-boot test configuration, adds explicit enable/disable/status commands, bounds diagnostic log growth, and describes staged updates with checked backups. Manual disable without a Mac was only a design question at this cutoff. The documented vehicle sequence begins with read-only checks and inactive installation before any persistent start.

The shared gate logic was built and simulated offline on 11 December. Its focused shell suite passed 68/68 cases across the tested host shells, including incomplete installs, invalid state files, early failure, stabilization and log bounds. The SAL management simulation passed 139/139; the wireless-adapter management simulation passed 227/227. The MIB's own QNX shell behavior, the combined startup on the vehicle, sleep/wake behavior, and multi-day reliability were still unverified. No D-stage vehicle action was authorized or performed by 11 December.

The [S6u report](s6u-usb-handoff.md) describes the last vehicle handoff observations before this offline plan.

The [first persistent vehicle start](dec12-persistent-vehicle-start.md) followed on 12 December; this page retains the 11 December preparation cutoff.
