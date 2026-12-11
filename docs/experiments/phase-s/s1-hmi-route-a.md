# Phase S1: analyze HMI route A

**Date:** 5 December 2026. **Evidence:** offline `sal.main` disassembly and decompilation of the P0254T HMI package. The extracted HMI code remained private. **Vehicle status:** H-A was not run.

The HMI's `updateDeviceConnectionState` handler treats state `Connected` with method `Carplay` or `CarplayVerified` as a CarPlay connection event. At that stage it does not look up the device ID or change its remembered device list. Its CarPlay state machine combines two conditions: the SAL CarPlay DSI service is registered and the connection event arrived. When both hold, it calls `sendStartService()`. That call builds the display/input configuration from HMI settings, including the 800×480 display, physical dimensions, rotary control, and audio/screen resources.

The later `Started` state does use a device ID. If it cannot find the ID in its list, the HMI falls back to its preconnected device and persists the selection. Thus a fabricated ID could leave an incorrect recent-device entry. `Disconnected` clears the connection condition and device selection so a later start can trigger `startService` again.

On the SAL side, `CommunicationSender::updateHmiDeviceConnectionState` at `0x153d9c` constructs and queues the status message. At this point the draft proposed capturing the connector's sender in a constructor hook, then sending `Connected` before SETUP, `Started` after session creation, and `Disconnected` on teardown. The later [queue analysis](s1-hmi-queue.md) found a simpler way to construct an independent sender without that hook.

H-A preserves the HMI's own display configuration. It still required device testing to see whether the HMI would switch to the wireless CarPlay image and how `Started` behaves without a USB entry. The HMI device ID is distinct from the iAP2 service-path argument resolved [later](s1-iap2-service-path.md); no private ID is included here.
