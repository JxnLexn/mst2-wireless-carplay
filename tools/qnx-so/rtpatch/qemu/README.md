# QNX 6.5 runtime patch experiment

This reproduces the 5 December 2026 QEMU experiment on an ARM QNX 6.5 guest (`virt`, Cortex-A15). It asks whether an `LD_PRELOAD` library can patch an `ET_EXEC` program's text in its own process. The source and build scripts are included; QNX and U-Boot binaries are supplied by the user.

1. Set `SDP` to your QNX 6.5 `target/qnx6/armle-v7` directory and run `sh ../build.sh` from this directory. The outputs are `../build/exec_test` and `../build/rtpatch.so`.
2. In a separate private work directory, put `rtpatch.so`; three copies of `exec_test` named `exec_base`, `exec_pre`, and `exec_src`; the required QNX boot files (`startup-virt`, `libstartup.a`, `devc-serdebug`, `procnto-smp`, `libc.so.3`, `cp`, `sleep`); and an empty `fat/` directory.
3. Use your QNX SDP's `mkifs` to build `rt_full.build` or `rt_ifs.build` to `fat/ifs.bin`. The build descriptions expect the SDP to be mounted at `/qnx` and the private work directory at `/w`; adjust these paths to your environment.
4. Run `UBOOT=/path/to/your/u-boot.bin python3 run_qemu.py /path/to/private/workdir`. Set `QEMU_ARM` if `qemu-system-arm` is not on `PATH`. Serial output is saved as `qemu.log` in the private work directory.

`rt_full.build` compares `mprotect`, `/proc/self/as`, and an anonymous private page copy. It also checks a parallel process and a subsequent clean run. `rt_ifs.build` checks the private page copy when the program starts directly from the boot image. Each executable in `/proc/boot` is launched once because a second launch returned `ENOENT` in the historical guest. The experiment therefore uses separate executable copies. The QNX shell hung after its first child in that guest, so the build descriptions issue commands directly in the boot script.

See the [public result](../../../../docs/experiments/phase-s/s1-qnx-runtime-patch.md). This is an isolated guest test; it does not install a patch on a head unit.
