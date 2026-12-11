#!/bin/sh
# Assemble and run historical T2/T3 in a private QNX 6.5 QEMU guest.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
SDPROOT=${SDPROOT:?Set SDPROOT to your QNX 6.5 SDP directory}
S=$SDPROOT/target/qnx6/armle-v7
BOOT=${BOOT:?Set BOOT to a private directory with your QNX boot files}
W=${W:-$(mktemp -d "${TMPDIR:-/tmp}/wcp-qemu-XXXXXX")}
"$HERE/../build.sh" qnx >/dev/null
SDP=$S "$HERE/build.sh" >/dev/null
mkdir -p "$W/fat"
for f in startup-virt libstartup.a devc-serdebug procnto-smp libc.so.3 cp sleep; do cp "$BOOT/$f" "$W/"; done
cp $S/sbin/io-pkt-v4 $S/sbin/ifconfig $S/lib/libsocket.so.3 $S/bin/ls $S/bin/pidin \
   $S/usr/sbin/slogger $S/bin/sloginfo $S/usr/bin/env "$W/"
python3 "$HERE/patch_iopkt.py" "$W/io-pkt-v4"
B="$HERE/../build"
cp "$B/qnx/wcp_s.so" "$W/"
for n in 1 2 3; do mkdir -p "$W/r$n"; cp "$B/qemu/sal_sim_good" "$W/r$n/tsd.mibstd2.sal.main"; done
cp "$B/qemu/sal_sim_good" "$W/sal_other"
cp "$B/qemu/sal_sim_bad" "$W/sal_bad"
cp "$HERE/wcps.build" "$W/"
docker run --rm --network none --platform=linux/amd64 -v "$SDPROOT:/qnx:ro" -v "$W:/w" -w /w wcp-qnx-mkifs:local \
  sh -c 'export QNX_HOST=/qnx/host/linux/x86 QNX_TARGET=/qnx/target/qnx6 MKIFS_PATH=/w:/qnx/target/qnx6/armle-v7/boot/sys:/qnx/target/qnx6/armle-v7/bin:/qnx/target/qnx6/armle-v7/usr/bin:/qnx/target/qnx6/armle-v7/lib; /qnx/host/linux/x86/usr/bin/mkifs wcps.build fat/ifs.bin'
python3 "$HERE/../../qnx-so/rtpatch/qemu/run_qemu.py" "$W"
sed -n '/@@START/,$p' "$W/qemu.log" | tr -d '\r' | grep -v '^$'
