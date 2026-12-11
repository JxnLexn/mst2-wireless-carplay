#!/bin/sh
# Build the pairing core. OUT can name a directory outside this repository.
#   build.sh host -> libwcp_core.dylib
#   build.sh qnx  -> wcp_core.so (QNX 6.5 armle-v7, clang and lld only)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
LLVM=${LLVM:-/opt/homebrew/opt/llvm/bin}
LLD=${LLD:-/opt/homebrew/bin/ld.lld}
SSL=${SSL:-/opt/homebrew/opt/openssl@3}
MC="$HERE/third_party/monocypher"
SRC="$HERE/wcp_core.c $MC/monocypher.c $MC/monocypher-ed25519.c"
WHAT=${1:-host}

if [ "$WHAT" = host ]; then
    OUT=${OUT:-$HERE/build/host}; mkdir -p "$OUT"
    "$LLVM/clang" -O2 -Wall -Wextra -shared -fPIC -o "$OUT/libwcp_core.dylib" $SRC \
        -L"$SSL/lib" -lcrypto
    echo "built: $OUT/libwcp_core.dylib"
    exit 0
fi

[ "$WHAT" = qnx ] || { echo "usage: build.sh host|qnx" >&2; exit 2; }
OUT=${OUT:-$HERE/build/qnx}; mkdir -p "$OUT"
QSO="$HERE/../qnx-so"
CFLAGS="--target=armv7a-none-eabi -mcpu=cortex-a9 -mfpu=vfpv3-d16 -mfloat-abi=softfp -mno-unaligned-access \
 -fPIC -O2 -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables \
 -fno-asynchronous-unwind-tables -Wall -Wextra -I$HERE/qnx_include"
LDFLAGS="-shared -T $QSO/qnx_so.ld --hash-style=sysv -z norelro -z max-page-size=0x1000 \
 --build-id=none -z noexecstack"

OBJS=""
for f in $SRC "$HERE/aeabi.c"; do
    o="$OUT/$(basename "$f" .c).o"
    "$LLVM/clang" $CFLAGS -c "$f" -o "$o"
    OBJS="$OBJS $o"
done

# Divide unresolved symbols between libcrypto.so.2 and libc.so.3.
"$LLVM/llvm-nm" -u -j $OBJS | grep -v ':$' | grep -v '^$' | sort -u > "$OUT/undef.txt"
"$LLVM/llvm-nm" --defined-only -j $OBJS | grep -v ':$' | grep -v '^$' | sort -u > "$OUT/def.txt"
UNDEF=$(comm -23 "$OUT/undef.txt" "$OUT/def.txt")
CRYPTO=$(printf '%s\n' $UNDEF | grep -E '^(BN_|RAND_)' || true)
LIBC=$(printf '%s\n' $UNDEF | grep -vE '^(BN_|RAND_)' || true)
python3 "$QSO/mkstub.py" libc.so.3 "$OUT/libc_stub.S" $LIBC
python3 "$QSO/mkstub.py" libcrypto.so.2 "$OUT/libcrypto_stub.S" $CRYPTO
"$LLVM/clang" $CFLAGS -c "$OUT/libc_stub.S" -o "$OUT/libc_stub.o"
"$LLVM/clang" $CFLAGS -c "$OUT/libcrypto_stub.S" -o "$OUT/libcrypto_stub.o"
"$LLD" -shared -soname libc.so.3 --hash-style=sysv -o "$OUT/libc.so.3" "$OUT/libc_stub.o"
"$LLD" -shared -soname libcrypto.so.2 --hash-style=sysv -o "$OUT/libcrypto.so.2" "$OUT/libcrypto_stub.o"

"$LLD" $LDFLAGS -soname wcp_core.so -o "$OUT/wcp_core.so" $OBJS \
    -L"$OUT" -l:libcrypto.so.2 -l:libc.so.3
python3 "$QSO/setflags.py" "$OUT/wcp_core.so"
printf '%s\n' $LIBC > "$OUT/needs-libc.txt"
printf '%s\n' $CRYPTO > "$OUT/needs-libcrypto.txt"
echo "built: $OUT/wcp_core.so"
