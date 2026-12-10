# Phase V4 V2 — module busy response

- **Performed:** 23 November 2026, one approved probe boot with the iPhone connected by Bluetooth and USB disconnected
- **Result:** the WA submitted three outgoing SPP requests; the module rejected each with `system_busy`

The one-boot selection was consumed and V4 ran from the staged path. Hands-free and audio connected normally. After the WA's own phonebook and message-profile requests, V4 submitted three `function=0x1` SPP requests. The WA delivered each as `BT_APPL_DEVICE_CONNECT_REQ` to the radio module. Each received an immediate `BT_APPL_DEVICE_CONNECT_CFM` with status `0x5` (`system_busy`). The original request was still in progress at those moments: phonebook connected shortly afterward, while the message-profile attempts failed with `operation_fail`.

These observations support a serialization issue at the radio module boundary. V4 did not establish an SPP link, and its conditional V3 payload step was not run. The initial V4 report did not evaluate an iPhone diagnostic archive. A later review of the same run's private iPhone capture found connections to channels 8, 13, and 2, with no channel-1 opening. The test consequently says nothing about iPhone pairing prompts or iAP2 responses on an established SPP link. Hands-free continued to work in the observed run.

The V4 report has no separate recorded V4 return check. The later V5 V0/V1 preflight found the original WA running without `armed` after an MIB restart, explicitly closing the V4 return stage. [Redacted event sequence](../../../evidence/phase-c/v4-vehicle-redacted.md) retains the distinction between the V4 run and that later confirmation.
