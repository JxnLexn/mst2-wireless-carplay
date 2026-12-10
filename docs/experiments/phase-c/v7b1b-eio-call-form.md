# After V7b-1b — resolve the first-transfer EIO offline

- **Historical analysis:** 23 November 2026
- **Evidence:** static analysis of the unit's I²C bridge and iAP2 authentication module, compared with [V2a](v7b1b-v2a-speed-result.md) and [V2b](v7b1b-v2b-usb-control.md)

The earlier device probe sent a register address as a one-byte `DCMD_I2C_SEND` transaction **with `stop=1`**, then planned a separate receive. The bridge's device-control path does not accept that form for a register selection: it returns an error before a useful bus transfer. That failure maps to the observed `EIO` on the very first step. Changing bus speed or running USB CarPlay beforehand cannot repair the request format.

The working `mm-ipod` path uses `DCMD_I2C_SENDRECV` for this device variant. It selects the register and receives its bytes in one request. The bridge also supports a register-only send with `stop=0` followed by a receive. Writes containing a register **and data** use the ordinary send form and were not reached by V7b-1 or V7b-1b.

This analysis corrects the earlier inference that the chip might be inaccessible without an attached USB iPhone. The V7b-1b measurements prove that **those particular requests** failed in both states. The static code path supplies a direct explanation for the failure, while actual chip access with the corrected form still required a vehicle test. The next offline variant, V7b-1c, changed reads to `SENDRECV` and kept the synthetic challenge and bounded transaction limits.
