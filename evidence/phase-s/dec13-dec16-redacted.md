# 13–16 December: selected redacted event sequence

This is a condensed, annotated sequence of separate vehicle checks, an offline package check and the hands-on 1.0 acceptance test. It is not a verbatim log export. Device addresses, private paths, keys, payloads and wall-clock timestamps are omitted.

```text
13 Dec · R2        Wireless session -> Wi-Fi off -> session ends
13 Dec · R2        Wi-Fi on -> no new invitation observed in the test window
13 Dec · R3        Wi-Fi off/on -> known endpoint becomes reachable again
13 Dec · R3        invitation accepted -> Wireless session returns without Mac invitation

13 Dec · R5 trial  Wireless works -> USB inserted -> MIB restarts
13 Dec · analysis  SAL backtrace -> original HTTP send path -> null client
14 Dec · combined Wireless/USB/Wireless works in a later one-boot test
14 Dec · combined USB guard records no intercepted send in that successful run
14 Dec · R5        persistent startup selects the new SAL library and stays stable

14 Dec · R4 observe  participant departure + data silence -> early close predicted
14 Dec · R4 active   two Wi-Fi-off runs -> wireless session closes after about 3.5–4 s
14 Dec · R4 active   Wi-Fi returns -> iPhone is invited -> next session starts
14 Dec · R4 auto     first persistent start selects R4; one further quick close observed

15 Dec · prior start  unfinished starts leave an early-failure lockout
16 Dec · recovery     old lockout state is reviewed and cleared before upgrade
16 Dec · 1.0 offline package and startup rules verified on host and ARM/QNX
16 Dec · 1.0 vehicle install -> four selections enabled -> regular restart
16 Dec · 1.0 evidence -> CONFIRMED flags=1111 waited=0 credit=0
16 Dec · 1.0 hands-on test confirms picture, sound, controls, Siri/phone,
                   Wi-Fi recovery and Wireless/USB transitions
```

The [R2/R3](../../docs/experiments/phase-s/dec13-r2-r3-reconnection.md), [R5/USB](../../docs/experiments/phase-s/dec13-dec14-r5-usb-and-control.md), [R4](../../docs/experiments/phase-s/dec14-r4-wifi-departure.md) and [1.0](../../docs/experiments/phase-s/dec14-dec16-wireless-carplay-1-0.md) reports give the context and limits for each line. In particular, the successful USB switch did not reproduce the earlier crash, and the 1.0 startup did not exercise its exceptional retry branches.
