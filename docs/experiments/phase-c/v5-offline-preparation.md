# Phase V5 — replace a message-profile request with outgoing SPP

- **Historical preparation:** 23 November 2026, after V4 returned `system_busy`
- **Public reconstruction:** a separate `probe-v5` build mode and synthetic host test
- **Vehicle state at preparation:** unchanged

V4 added SPP immediately after a stock connection request. The radio module rejected that overlapping request. V5 changed the hook at the existing `ConnectDevice` call site: when the stock request was for the message profile (`function=0x400`), the probe substituted one SPP request (`function=0x1`, instance 0). Phonebook and other profile requests kept their original arguments.

The substitution required a successful hands-free connection to the same paired phone, no active SPP session, fewer than three previous substitutions in the boot, and at least 20 seconds since the last one. After SPP connected, V5 retained the C2 v3 bounded detection/link-SYN sender and C2 v2 disconnect hook. It did not change the Golf's stock SPP UUID.

The historical offline verifier and host simulation passed before the vehicle run. The [public `probe-v5` reconstruction](../../../tools/README.md#phase-v5-outgoing-spp-substitution) has its own build, structural verifier, and synthetic host checks. Its executable hash differs from the private historical test binary. [Offline evidence](../../../evidence/phase-c/v5-offline-verification.md) records the current reproduction checks.

The question for the vehicle stage was whether the module would accept the request, open the iPhone's RFCOMM channel 1, and receive an iAP2 response. A successful request alone would not have answered the last two parts.
