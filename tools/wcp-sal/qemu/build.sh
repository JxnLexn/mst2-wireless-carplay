#!/bin/sh
# Build the QEMU SAL simulator using user-supplied QNX 6.5 SDP files.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
QSO="$HERE/../../qnx-so"
LLVM=${LLVM:-/opt/homebrew/opt/llvm/bin}
LLD=${LLD:-/opt/homebrew/bin/ld.lld}
SDP=${SDP:?Set SDP to your QNX 6.5 target/qnx6/armle-v7 directory}
OUT="$HERE/../build/qemu"; mkdir -p "$OUT"
CF="--target=armv7a-none-eabi -marm -mcpu=cortex-a9 -mfpu=vfpv3-d16 -mfloat-abi=softfp -mno-unaligned-access \
 -O1 -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables \
 -fno-asynchronous-unwind-tables -Wall -Wextra -Werror -I$HERE/../qnx_include"
"$LLVM/clang" $CF -c "$HERE/sal_sim.c" -o "$OUT/sal_sim.o"
for v in good bad; do
    D=""; [ $v = bad ] && D="-DBAD"
    "$LLVM/clang" $CF $D -c "$HERE/sal_sim.S" -o "$OUT/sal_sim_$v.o"
    "$LLD" -m armelf --image-base=0x100000 -z max-page-size=0x1000 -z norelro --no-rosegment \
      --hash-style=sysv --build-id=none --section-start=simtext=0x15224c \
      -dynamic-linker /usr/lib/ldqnx.so.2 -o "$OUT/sal_sim_$v" \
      "$SDP/lib/crt1.o" "$SDP/lib/crti.o" "$OUT/sal_sim.o" "$OUT/sal_sim_$v.o" \
      "$SDP/lib/libsocket.so.3" "$SDP/lib/libc.so.3" "$SDP/lib/crtn.o"
    python3 "$QSO/setflags.py" "$OUT/sal_sim_$v"
done
echo "built: $OUT/sal_sim_good $OUT/sal_sim_bad"
