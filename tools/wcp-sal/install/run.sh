#!/bin/sh
# One-boot SAL selector: consume armed before preload; otherwise start stock.
stock=/tsd/bin/sal/tsd.mibstd2.sal.main
base=/tsd/var/wcp-pair
mode=
if [ -f "$base/armed" ] && [ ! -L "$base/armed" ]; then
	mode=$(cat "$base/armed" 2>/dev/null)
	if [ "$WCP_DRY" != 1 ]; then
		rm -f "$base/armed"
		sync
		[ -e "$base/armed" ] && mode=
	fi
fi
lib=
case "$mode" in
lib) lib=$base/wcp_s.so ;;
esac
if [ -n "$lib" ] && [ -f "$lib" ] && [ ! -L "$lib" ]; then
	if [ "$WCP_DRY" = 1 ]; then
		echo "WCP_DRY $mode $lib"
		exit 0
	fi
	echo "$mode" >>"$base/started" 2>/dev/null
	LD_PRELOAD=$lib
	export LD_PRELOAD
	exec "$stock" "$@"
fi
if [ "$WCP_DRY" = 1 ]; then
	echo "WCP_DRY stock $stock"
	exit 0
fi
unset LD_PRELOAD
exec "$stock" "$@"
