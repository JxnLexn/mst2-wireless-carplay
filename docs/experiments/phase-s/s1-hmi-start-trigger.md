# Phase S1: find the HMI start trigger

**Date:** 5 December 2026. **Evidence:** offline disassembly of P0254T `sal.main` and comparison of private USB and H1b session logs. **Vehicle status:** the proposed wireless HMI path was not tested.

In the normal USB path, the connector switches USB, starts `mm-ipod`/iAP2, loads NCM, and reports `updateHmiDeviceConnectionState(Connected, CarplayVerified)`. Four milliseconds later, the HMI calls `startService` with its actual `ServiceConfiguration`. The SAL forwards that as `requestHmiStartService`, changes the manager from `Idle` to `Connecting`, and configures the display window and HID devices. The observed USB configuration included 800×480 pixels, 174×105 mm, a rotary control, and audio/screen resources. Roughly two seconds later, session creation led to `Started` and Bluetooth deactivation.

The H1b wireless SETUP arrived while the manager was `Idle`, 59 seconds after USB teardown. The preceding initialization, HMI `Connected`, `startService`, and configuration steps had not run. This explains why the prior H1 attempt depended on HID state left by a USB session and why H1b reached `carPlayCreated` without an `EAPService`.

Three offline routes were identified:

- **H-A:** report the wireless device as `Connected` to the HMI before forwarding SETUP. Let the HMI provide its own display and input configuration. Its acceptance of an ID without a USB entry still needed analysis.
- **H-B:** call `requestHmiStartService` with a saved configuration. This could set up display/HID, while the HMI's own connection state and screen switching needed separate handling.
- **H-C:** trigger the USB-oriented `CarplayConnector`. Its USB switch and NCM setup make this the broadest change.

The next offline task was H-A: trace the SAL-to-HMI sender and the HMI's response to a `Connected` message. The path argument to `requestInitIAP2Connection` was still unresolved at this point; [the later 8.7 analysis](s1-iap2-service-path.md) corrected the initial device-ID interpretation.
