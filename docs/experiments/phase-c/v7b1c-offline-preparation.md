# Phase V7b-1c — use the bridge's combined register read

- **Historical preparation:** 23 November 2026
- **Starting point:** [the I²C call-form analysis](v7b1b-eio-call-form.md)
- **Status at this point:** built and verified offline; no V7b-1c vehicle run recorded

V7b-1 and V7b-1b selected a register with a one-byte `SEND` using `stop=1`. Static analysis showed why the bridge rejected that form. V7b-1c changed each read to `DCMD_I2C_SENDRECV`: a one-byte register selection and the requested read length in one command. Its short preflight also used `SENDRECV`. Writes, the 50 kHz fallback, the three-test limit, the 3 s sequence budget, and the synthetic public challenge remained bounded as before. The probe still sent neither certificate nor signature to the iPhone.

The historical host fixture passed **144/144** checks against a bridge simulation that rejects the old request and accepts the corrected combined read. The [public reconstruction and commands](../../../tools/README.md#phase-v7b-1c-combined-register-read) also pass 144/144. The private rebuilt artifact passed the structural verifier: four reviewed hooks, no unrelated original-byte changes, the same nine-step register sequence, and the selected device-control commands. The generated artifact remains outside this repository and differs from the historical file.

The corrected read form had not been tested on the vehicle at this historical point. The subsequent work moved to a separate V7b-2 implementation, which combined chip access with Bluetooth authentication responses.
