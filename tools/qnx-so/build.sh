#!/bin/sh
# Build hook_probe.so for QNX 6.5 armle-v7 with clang and lld only.
# Output goes to $OUT (default: build/).
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${OUT:-$HERE/build}
LLVM=${LLVM:-/opt/homebrew/opt/llvm/bin}
LLD=${LLD:-/opt/homebrew/bin/ld.lld}
mkdir -p "$OUT"
# Match the observed platform: ARMv7-A, VFPv3-D16, softfp.
CFLAGS="--target=armv7a-none-eabi -mcpu=cortex-a9 -mfpu=vfpv3-d16 -mfloat-abi=softfp -mno-unaligned-access \
 -fPIC -O2 -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables \
 -fno-asynchronous-unwind-tables -Wall -Wextra"
# Match the observed loader shape: DT_HASH, REL, two LOAD segments.
LDFLAGS="-shared -T $HERE/qnx_so.ld --hash-style=sysv -z norelro -z max-page-size=0x1000 \
 --build-id=none -z noexecstack"

python3 "$HERE/mkstub.py" libc.so.3 "$OUT/libc_stub.S" dlsym write
"$LLVM/clang" $CFLAGS -c "$OUT/libc_stub.S" -o "$OUT/libc_stub.o"
"$LLD" -shared -soname libc.so.3 --hash-style=sysv -o "$OUT/libc.so.3" "$OUT/libc_stub.o"

"$LLVM/clang" $CFLAGS -c "$HERE/hook_probe.c" -o "$OUT/hook_probe.o"
"$LLD" $LDFLAGS -soname hook_probe.so -o "$OUT/hook_probe.so" "$OUT/hook_probe.o" \
  -L"$OUT" -l:libc.so.3

python3 "$HERE/setflags.py" "$OUT/hook_probe.so"
echo "built: $OUT/hook_probe.so"
