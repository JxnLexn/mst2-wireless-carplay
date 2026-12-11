#!/bin/sh
# Local-only test of the one-boot SAL selector in a temporary directory.
set -u
src=$(cd "$(dirname "$0")" && pwd)/install/run.sh
box=$(mktemp -d "${TMPDIR:-/tmp}/wcp-sal-run.XXXXXX")
trap 'rm -rf "$box"' EXIT
mkdir -p "$box/var" "$box/bin"
sed -e "s#/tsd/var/wcp-pair#$box/var#g" -e "s#/tsd/bin/sal/tsd.mibstd2.sal.main#$box/bin/stock#" "$src" >"$box/run.sh"
printf '#!/bin/sh\necho "stock pre=${LD_PRELOAD:-} $*"\n' >"$box/bin/stock"; chmod 755 "$box/bin/stock"
printf 'ELF' >"$box/var/wcp_s.so"
L=$box/var/wcp_s.so
fail=0
t() { # Name, expected output, expected armed state (present/absent)
	got=$(sh "$box/run.sh" -x 2>&1)
	state=absent; [ -e "$box/var/armed" ] && state=present
	if [ "$got" = "$2" ] && [ "$state" = "$3" ]; then echo "ok      $1"; else echo "FAIL  $1: '$got' armed=$state"; fail=1; fi
}
sh -n "$src" && echo "ok      syntax (sh -n)" || { echo "FAIL  syntax"; fail=1; }
t "without armed -> stock without preload" "stock pre= -x" absent
echo lib >"$box/var/armed"; t "armed=lib -> stock with preload; armed consumed" "stock pre=$L -x" absent
t "second start -> without preload" "stock pre= -x" absent
LD_PRELOAD=/fremd; export LD_PRELOAD; t "inherited LD_PRELOAD removed without armed" "stock pre= -x" absent; unset LD_PRELOAD
echo unsinn >"$box/var/armed"; t "unknown armed value -> stock; armed consumed" "stock pre= -x" absent
echo lib >"$box/var/armed"; mv "$L" "$box/var/x"; ln -s "$box/var/x" "$L"; t "library symlink -> stock" "stock pre= -x" absent
rm "$L"; mv "$box/var/x" "$L"
echo lib >"$box/var/armed"; mv "$L" "$box/var/x"; t "missing library -> stock" "stock pre= -x" absent; mv "$box/var/x" "$L"
ln -s "$box/var/elsewhere" "$box/var/armed"; echo lib >"$box/var/elsewhere"; t "armed symlink -> stock" "stock pre= -x" present
rm -f "$box/var/armed" "$box/var/elsewhere"
echo lib >"$box/var/armed"
got=$(WCP_DRY=1 sh "$box/run.sh"); [ "$got" = "WCP_DRY lib $L" ] && [ -e "$box/var/armed" ] \
	&& echo "ok      WCP_DRY=1 shows decision, preserves armed" || { echo "FAIL  DRY: '$got'"; fail=1; }
rm -f "$box/var/armed"
got=$(WCP_DRY=1 sh "$box/run.sh"); [ "$got" = "WCP_DRY stock $box/bin/stock" ] \
	&& echo "ok      WCP_DRY=1 without armed -> stock" || { echo "FAIL  DRY stock: '$got'"; fail=1; }
[ "$(cat "$box/var/started")" = "lib" ] && echo "ok      started log" || { echo "FAIL  started"; fail=1; }
[ $fail = 0 ] && echo "TOTAL ok" || echo "TOTAL Fehler"
exit $fail
