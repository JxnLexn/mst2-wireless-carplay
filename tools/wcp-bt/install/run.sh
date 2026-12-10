#!/bin/sh
# Phase C start gate for the iMX6.WLAdapter service.
# Adapted from the MIB STD2 WirelessBridge boot selector (MIT, Copyright (c)
# 2026 MIB STD2 WirelessBridge contributors); see the third_party license.
# The stock executable is selected unless a regular, non-symlink armed file
# names an available probe, restore, WMM, or ADF variant. The permit is removed before exec,
# so the next supervisor start or vehicle boot selects the stock executable.
# WCP_DRY=1 reports the decision without starting a process or consuming armed.
stock=/tsd/bin/wirelessadapter/tsd.mibstd2.system.wirelessadapter.main
base=/tsd/var/wcp-bt
mode=
if [ -f "$base/armed" ] && [ ! -L "$base/armed" ]; then
    mode=$(cat "$base/armed" 2>/dev/null)
    if [ "$WCP_DRY" != 1 ]; then
        rm -f "$base/armed"
        sync
        [ -e "$base/armed" ] && mode=
    fi
fi
case "$mode" in
probe) bin=$base/wa.probe ;;
restore) bin=$base/wa.restore ;;
wmm) bin=$base/wa.wmm ;;
adf) bin=$base/wa.adf ;;
adf2) bin=$base/wa.adf2 ;;
adfw) bin=$base/wa.adfw ;;
adft) bin=$base/wa.adft ;;
adfc) bin=$base/wa.adfc ;;
adfe) bin=$base/wa.adfe ;;
*) bin= ;;
esac
if [ -n "$bin" ] && [ -f "$bin" ] && [ -x "$bin" ] && [ ! -L "$bin" ]; then
    if [ "$WCP_DRY" = 1 ]; then
        echo "WCP_DRY $mode $bin"
        exit 0
    fi
    echo "$mode" >>"$base/started" 2>/dev/null
    exec "$bin" "$@"
fi
if [ "$WCP_DRY" = 1 ]; then
    echo "WCP_DRY stock $stock"
    exit 0
fi
exec "$stock" "$@"
