#!/bin/sh
# Run the published Phase C start gate with dummy executables in a temp dir.
set -u
source_file=$(cd "$(dirname "$0")" && pwd)/install/run.sh
box=$(mktemp -d "${TMPDIR:-/tmp}/wcp-gate.XXXXXX") || exit 1
trap 'rm -rf "$box"' EXIT
mkdir -p "$box/var" "$box/bin"
sed -e "s#/tsd/var/wcp-bt#$box/var#g" \
    -e "s#/tsd/bin/wirelessadapter/tsd.mibstd2.system.wirelessadapter.main#$box/bin/stock#" \
    "$source_file" >"$box/run.sh"
for name in stock probe restore wmm adf adf2 adfw adft adfc adfe; do
    case "$name" in
    stock) target=$box/bin/stock ;;
    *) target=$box/var/wa.$name ;;
    esac
    printf '#!/bin/sh\necho "%s $*"\n' "$name" >"$target"
    chmod 755 "$target"
done

fail=0
test_case() {
    got=$(sh "$box/run.sh" -control=x 2>&1)
    state=gone
    [ -e "$box/var/armed" ] && state=present
    if [ "$got" = "$2" ] && [ "$state" = "$3" ]; then
        echo "ok: $1"
    else
        echo "FAIL: $1 (result=$got, armed=$state)"
        fail=1
    fi
}

sh -n "$source_file" || exit 1
test_case "no permit selects stock" "stock -control=x" gone
echo probe >"$box/var/armed"
test_case "probe permit is consumed" "probe -control=x" gone
test_case "next start selects stock" "stock -control=x" gone
echo restore >"$box/var/armed"
test_case "restore permit is consumed" "restore -control=x" gone
echo wmm >"$box/var/armed"
test_case "wmm permit is consumed" "wmm -control=x" gone
test_case "next start after wmm selects stock" "stock -control=x" gone
echo adf >"$box/var/armed"
test_case "adf permit is consumed" "adf -control=x" gone
test_case "next start after adf selects stock" "stock -control=x" gone
echo adf2 >"$box/var/armed"
test_case "adf2 permit is consumed" "adf2 -control=x" gone
test_case "next start after adf2 selects stock" "stock -control=x" gone
echo adfw >"$box/var/armed"
test_case "adfw permit is consumed" "adfw -control=x" gone
test_case "next start after adfw selects stock" "stock -control=x" gone
echo adft >"$box/var/armed"
test_case "adft permit is consumed" "adft -control=x" gone
test_case "next start after adft selects stock" "stock -control=x" gone
echo adfc >"$box/var/armed"
test_case "adfc permit is consumed" "adfc -control=x" gone
test_case "next start after adfc selects stock" "stock -control=x" gone
echo adfe >"$box/var/armed"
test_case "adfe permit is consumed" "adfe -control=x" gone
test_case "next start after adfe selects stock" "stock -control=x" gone
echo unknown >"$box/var/armed"
test_case "unknown permit selects stock" "stock -control=x" gone
echo probe >"$box/var/armed"
chmod 644 "$box/var/wa.probe"
test_case "non-executable probe selects stock" "stock -control=x" gone
chmod 755 "$box/var/wa.probe"
mv "$box/var/wa.probe" "$box/var/real-probe"
ln -s "$box/var/real-probe" "$box/var/wa.probe"
echo probe >"$box/var/armed"
test_case "symlinked probe selects stock" "stock -control=x" gone
rm "$box/var/wa.probe"
mv "$box/var/real-probe" "$box/var/wa.probe"
ln -s "$box/var/other" "$box/var/armed"
echo probe >"$box/var/other"
test_case "symlinked permit selects stock" "stock -control=x" present
rm -f "$box/var/armed" "$box/var/other"
echo probe >"$box/var/armed"
got=$(WCP_DRY=1 sh "$box/run.sh")
if [ "$got" = "WCP_DRY probe $box/var/wa.probe" ] && [ -f "$box/var/armed" ]; then
    echo "ok: dry run reports probe without consuming permit"
else
    echo "FAIL: dry run with probe"
    fail=1
fi
rm -f "$box/var/armed"
got=$(WCP_DRY=1 sh "$box/run.sh")
if [ "$got" = "WCP_DRY stock $box/bin/stock" ]; then
    echo "ok: dry run reports stock"
else
    echo "FAIL: dry run with stock"
    fail=1
fi
expected=$(printf 'probe\nrestore\nwmm\nadf\nadf2\nadfw\nadft\nadfc\nadfe')
if [ "$(cat "$box/var/started")" = "$expected" ]; then
    echo "ok: only selected copies enter start log"
else
    echo "FAIL: start log"
    fail=1
fi
echo "Overall: $([ "$fail" = 0 ] && echo pass || echo fail)"
exit "$fail"
