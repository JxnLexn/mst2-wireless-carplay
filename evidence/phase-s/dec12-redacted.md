# 12 December: selected redacted event sequence

This is a condensed, annotated sequence from the private vehicle records. It omits network and device identifiers, precise times, keys, payloads and private paths. It is not a verbatim log export; separate runs are kept separate.

```text
Persistent start  wireless adapter selected -> SAL library selected
Persistent start  both watchers stable -> both early-failure counters zero
Persistent start  driver confirms Wireless CarPlay

USB follow-up    Wireless session -> cable inserted -> USB CarPlay
USB follow-up    cable removed -> Wireless CarPlay returns
USB follow-up    music paused at both transitions; manual Play resumes it

Music trial      invitation HTTP 200 -> no Wireless session
Music trial      USB starts after Wi-Fi off and cable reconnect
Control start    test option absent -> Wireless CarPlay starts automatically

USB removal      delayed invitation -> HTTP 200 -> wireless connection
USB removal      event channel absent after setup -> session ends
USB removal      one diagnostic Mac invitation -> picture data

Wi-Fi pause      iPhone rejoins Golf hotspot -> no MIB re-invitation
Wi-Fi pause      one diagnostic Mac invitation -> CarPlay picture returns

Session end A    picture channel ends -> UDP send error -> wireless cleanup
Session end B    picture channel ends -> UDP send errors -> wireless cleanup
```

Interpretation and limits are in the [persistent-start](../../docs/experiments/phase-s/dec12-persistent-vehicle-start.md), [connection follow-up](../../docs/experiments/phase-s/dec12-connection-followup.md), [offline reconnection](../../docs/experiments/phase-s/dec12-reconnection-offline.md) and [diagnostic safety](../../docs/experiments/phase-s/dec12-recovery-and-diagnostics.md) reports.
