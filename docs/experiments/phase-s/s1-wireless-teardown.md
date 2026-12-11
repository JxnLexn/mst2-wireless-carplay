# Phase S1: analyze wireless teardown

**Date:** 5 December 2026. **Evidence:** offline `sal.main` disassembly and private USB teardown logs from 21 November and 5 December. **Vehicle status:** the proposed wireless cleanup was untested.

The USB logs show a repeatable order: connection loss, session finalization, video/audio shutdown and manager return to `Idle`, followed by connector cleanup. The connector then stops the iAP2 service, restores USB routing, reports `Disconnected` to the HMI using the `Carplay` method, and closes firewall ports. Because the proposed wireless path leaves the USB connector idle, the manager's state updates do not cause the connector to send those final HMI/iAP2 actions.

Two cleanup tasks were identified for the proposed library. It should stop the `EAPService` started for the wireless session and send `Disconnected` to the HMI. The latter is necessary to clear the HMI's CarPlay-connected condition before a subsequent session. A wireless-session marker would keep this path separate from ordinary USB teardown. A timeout fallback was proposed if a lost Wi-Fi control connection did not deliver a normal finalization event; the plug-in's timeout behavior was unverified.

**Historical correction:** the 5 December draft assigned the normal finalization hook to `0x187164`. Subsequent analysis identified that address as the *failure* handler; normal finalization takes a different manager callback. The `0x187164` hook location from this draft must not be used as the normal teardown implementation. This entry preserves the original reasoning while marking its invalidated address explicitly.

This analysis did not test a completed wireless session, repeated reconnect, or the timeout fallback at the vehicle.
