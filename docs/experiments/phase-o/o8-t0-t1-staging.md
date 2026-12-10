# Phase O8 T0–T1 — preflight and inactive staging

- **Performed:** 20 November 2026, following the [offline preparation](o8-module-clock-preparation.md)
- **Result:** T0 passed; two T1 attempts stopped before installation, and a third attempt staged the read-only probe while the original adapter remained selected

T0 read the vehicle's current state. The original wireless adapter was running from its stock path and there was no armed selection. The E1 start gate and inactive `wa.adfw` copy were present. The O8 `adft` copy was intended to be staged behind that gate before a separately approved one-boot clock measurement.

## Two stopped T1 attempts

The first two approved installation attempts did not complete. Larger packets sent **from the Mac to the MIB** were being lost: the recorded ping checks lost about half the 500-byte probes, three quarters of the 1,000-byte probes, and all probes at 1,200 bytes or above. Small packets and the reverse direction worked. The FTP server acknowledged the transfer setup but then waited for missing upload data. No `adft` executable was installed, the previous start gate remained active, and a leftover empty temporary `run.sh.new` file was not used by the gate.

The contemporaneous record considered radio interference as a possibility because the Mac used a low data rate despite a strong received signal. Its cause was not established by these checks. The user corrected the connection problem before a third attempt; the project did not treat the interrupted uploads as a successful installation.

## Successful third T1 attempt

Before retrying, pings with payloads up to 1,472 bytes completed without loss. The approved third attempt uploaded the historical `wa.adft` copy and updated gate, verified SHA-256 and shell syntax, and moved the staged files into place. With no armed selection, the gate still chose the original wireless adapter. The empty temporary file from the earlier failures was replaced.

The [redacted T0–T1 sequence](../../../evidence/phase-o/o8-t0-t1-redacted.md) keeps the failed and successful attempts separate. At the end of T1, the clock probe had been installed **inactive**; the module-clock measurement had not yet run. T2 is the separately approved one-boot test.
