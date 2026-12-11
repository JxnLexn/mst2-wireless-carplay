#!/bin/sh
# Build an ET_EXEC test program at 0x100000 and a patch library.
# Requires clang/lld and four user-supplied QNX 6.5 SDP link inputs.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
QSO="$HERE/.."
LLVM=${LLVM:-/opt/homebrew/opt/llvm/bin}
LLD=${LLD:-/opt/homebrew/bin/ld.lld}
SDP=${SDP:?Set SDP to your QNX 6.5 target/qnx6/armle-v7 directory}
OUT="$HERE/build"; mkdir -p "$OUT"
CF="--target=armv7a-none-eabi -marm -mcpu=cortex-a9 -mfpu=vfpv3-d16 -mfloat-abi=softfp -mno-unaligned-access \
 -O1 -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -Wall -Wextra"

# Test program
"$LLVM/clang" $CF -c "$HERE/exec_test.c" -o "$OUT/exec_test.o"
"$LLD" -m armelf --image-base=0x100000 -z max-page-size=0x1000 -z norelro --no-rosegment --hash-style=sysv \
  --build-id=none --export-dynamic -dynamic-linker /usr/lib/ldqnx.so.2 \
  -o "$OUT/exec_test" "$SDP/lib/crt1.o" "$SDP/lib/crti.o" "$OUT/exec_test.o" \
  "$SDP/lib/libc.so.3" "$SDP/lib/crtn.o"
python3 "$QSO/setflags.py" "$OUT/exec_test"

# Library (same build path as tools/qnx-so)
"$LLVM/clang" $CF -fPIC -c "$HERE/rtpatch.c" -o "$OUT/rtpatch.o"
python3 "$QSO/mkstub.py" libc.so.3 "$OUT/libc_stub.S" write dlsym mprotect msync mmap64 __get_errno_ptr open lseek close getenv
"$LLVM/clang" --target=armv7a-none-eabi -c "$OUT/libc_stub.S" -o "$OUT/libc_stub.o"
"$LLD" -shared -soname libc.so.3 --hash-style=sysv -o "$OUT/libc.so.3" "$OUT/libc_stub.o"
"$LLD" -shared -T "$QSO/qnx_so.ld" --hash-style=sysv -z norelro -z max-page-size=0x1000 \
  --build-id=none -z noexecstack -soname rtpatch.so -o "$OUT/rtpatch.so" "$OUT/rtpatch.o" \
  -L"$OUT" -l:libc.so.3
python3 "$QSO/setflags.py" "$OUT/rtpatch.so"
echo "built: $OUT/exec_test $OUT/rtpatch.so"
