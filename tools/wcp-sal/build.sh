#!/bin/sh
# Build the historical Phase S host fixture or QNX ARM library.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
LLVM=${LLVM:-/opt/homebrew/opt/llvm/bin}
LLD=${LLD:-/opt/homebrew/bin/ld.lld}
WHAT=${1:-host}

if [ "$WHAT" = host ]; then
    OUT="$HERE/build/host"; mkdir -p "$OUT"
    "$LLVM/clang" -O1 -g -Wall -Wextra -Werror -fsanitize=thread -o "$OUT/test_wcp_s" \
        "$HERE/wcp_s.c" "$HERE/test_wcp_s.c"
    echo "built: $OUT/test_wcp_s"
    exit 0
fi

[ "$WHAT" = qnx ] || { echo "usage: build.sh host|qnx" >&2; exit 2; }
OUT="$HERE/build/qnx"; mkdir -p "$OUT"
QSO="$HERE/../qnx-so"
CFLAGS="--target=armv7a-none-eabi -marm -mcpu=cortex-a9 -mfpu=vfpv3-d16 -mfloat-abi=softfp -mno-unaligned-access \
 -fPIC -O2 -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables \
 -fno-asynchronous-unwind-tables -fvisibility=hidden -Wall -Wextra -Werror -I$HERE/qnx_include"
LDFLAGS="-shared -T $QSO/qnx_so.ld --hash-style=sysv -z norelro -z max-page-size=0x1000 \
 --build-id=none -z noexecstack"

OBJS=""
for f in wcp_s.c wcp_qnx.c; do
    o="$OUT/$(basename "$f" .c).o"
    "$LLVM/clang" $CFLAGS -c "$HERE/$f" -o "$o"
    OBJS="$OBJS $o"
done
"$LLVM/llvm-nm" -u -j $OBJS | grep -v ':$' | grep -v '^$' | sort -u > "$OUT/undef.txt"
"$LLVM/llvm-nm" --defined-only -j $OBJS | grep -v ':$' | grep -v '^$' | sort -u > "$OUT/def.txt"
LIBC=$(comm -23 "$OUT/undef.txt" "$OUT/def.txt")
python3 "$QSO/mkstub.py" libc.so.3 "$OUT/libc_stub.S" $LIBC
"$LLVM/clang" $CFLAGS -c "$OUT/libc_stub.S" -o "$OUT/libc_stub.o"
"$LLD" -shared -soname libc.so.3 --hash-style=sysv -o "$OUT/libc.so.3" "$OUT/libc_stub.o"
"$LLD" $LDFLAGS -soname wcp_s.so -o "$OUT/wcp_s.so" $OBJS -L"$OUT" -l:libc.so.3
python3 "$QSO/setflags.py" "$OUT/wcp_s.so"
printf '%s\n' $LIBC > "$OUT/needs-libc.txt"
echo "built: $OUT/wcp_s.so"
