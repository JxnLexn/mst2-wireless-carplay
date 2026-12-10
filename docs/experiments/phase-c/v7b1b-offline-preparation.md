# Phase V7b-1b — compare I²C bus speed and USB state

- **Historical preparation:** 23 November 2026
- **Starting point:** [V7b-1's bounded EIO result](v7b1-v2-device-result.md)
- **Status at this point:** offline build and checks complete; vehicle comparison pending

V7b-1 could open and lock the device, but its first register transfer returned `EIO` without a USB iPhone. The next probe separated two then-plausible explanations: a bus speed of 40 kHz instead of the 50 kHz used by `mm-ipod`, or a device state that depended on an attached Apple device or earlier USB access.

V7b-1b kept the V7a identification flow and the local synthetic challenge. Its first device test tried register `0x00` for at most 20 attempts at the existing speed. After a failure it set 50 kHz once, then attempted the same bounded nine-step sequence as V7b-1. It allowed up to three tests per adapter start, one per eligible Bluetooth SPP session, so a second test could follow a USB connection in the same boot. It did not send a certificate or signature to the iPhone.

The historical synthetic host passed 143/143 checks. The [public reconstruction](../../../tools/README.md#phase-v7b-1b-bus-speed-comparison) passes 143/143 with a synthetic device. A private P0254T build passed the structural verifier with four reviewed hooks, one reused program header, unchanged original bytes outside the header and hooks, the bounded register table, and the single 50 kHz speed command. The public builder's artifact differs from the historical vehicle copy. No device-specific configuration or MFi material is in this repository.
