# Phase V4 — prepare an outgoing SPP probe

- **Historical preparation:** 21 November 2026
- **Public reconstruction:** source and host checks published later from retained records
- **Vehicle state at preparation:** unchanged

V4 was designed to call the original `ConnectDevice` first and then request SPP (`function=0x1`, instance 0) for the same paired phone. It required a successful hands-free connection to that phone, no active SPP session, and a stock call that was itself for another profile. The probe allowed at most three outgoing requests per boot, separated by at least 20 seconds. On a successful SPP connection, it reused the bounded C2 v3 detection and link-SYN sender and the C2 v2 disconnect-mask hook. It left the Golf's stock SPP UUID unchanged.

The [public source and verifier](../../../tools/README.md#phase-v4-outgoing-spp-probe) reconstruct this behavior with an additional hook at the WA's existing `ConnectDevice` call site. The historical offline build and host simulation passed. The published reconstruction was separately built and checked; its bytes and hash differ from the historical vehicle binary. [Offline evidence](../../../evidence/phase-c/v4-offline-verification.md) records the current reproduction checks.

The experiment asked whether the module could reach the iPhone's channel-1 iAP service. A successful `ConnectDevice` request alone would not demonstrate an RFCOMM link or iAP2 exchange.
