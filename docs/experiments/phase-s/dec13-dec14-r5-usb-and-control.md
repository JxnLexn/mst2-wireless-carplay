# 13–14 December: R5 control path and USB handoff

**Performed:** separate one-boot and persistent Golf checks on 13–14 December 2026. **Evidence:** MIB/SAL event records, one crash backtrace, offline QNX checks and hands-on observations. The private crash dump and traffic captures are not distributed here.

## The first R5 control test

The first R5 control variant started Wireless CarPlay. I confirmed music and navigation, including ending a route during a voice recording. On USB insertion the MIB restarted. A saved SAL backtrace reached the original AirPlay library's `HTTPClientSendMessage` during a mode change; the HTTP client pointer was null. The trace is consistent with a session being torn down between a client check and the send. It does not show which component changed the state, and one failure cannot isolate R5 as the sole cause.

The test variant was returned to the prior R3 configuration. A separate guard was then checked under ARM/QNX against the original AirPlay import. It rejects a missing client or message with the library's existing error status and leaves valid sends on the original path. This is a bounded response to the observed null-client condition; an invalid non-null pointer remains outside its check.

## Vehicle follow-ups on 14 December

A combined one-boot test brought together R5, the USB guard and passive diagnostics. In one run iOS ended its wireless network process under a memory high-water condition. Following an IP loss, a later invitation brought back picture data in roughly nine seconds. That OS event and the subsequent recovery are observations from this run, not a general cause for all earlier disconnections.

A second run completed navigation endings, an ending during voice recording, an iPhone Wi-Fi off/on cycle, and Wireless → USB → Wireless. The MIB recorded 120 matched control replies without a send error and 2,128 microphone packets in the longer measured section without a send error. No guarded USB send was reported. The successful USB transition therefore demonstrates that this path worked in the run; it does not exercise the earlier rare null-client race.

Across three wireless sessions, the iPhone's `/info` phase took 7.341, 4.322 and 4.459 seconds; the corresponding USB reference was about 33 ms. The MIB submitted each response within milliseconds. The reason for the wireless delay was unresolved at this point.

R5 with the USB guard was later installed as the persistent SAL library. A following start selected it with both start watchers stable and zero early-failure counters. Wireless CarPlay, music and voice use worked in that check. The earlier R3 state remained backed up. [R4](dec14-r4-wifi-departure.md) was developed as a separate session-ending layer before the components were combined for [1.0](dec14-dec16-wireless-carplay-1-0.md).

## What this established

R5 improved recovery and USB coexistence in observed vehicle runs. The null-client guard passed the offline test, and the original crash condition was not deliberately recreated in the Golf. Startup success, a received HTTP 200 response, and a visible CarPlay session remain separate evidence points.
