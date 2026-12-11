# Phase S: O2/O3 manager reset and access

**Date:** 5 December 2026. **Evidence:** offline P0254T SAL disassembly and HMI decompilation, compared with USB teardown logs. **Vehicle status:** the proposed wireless fallback was untested.

**O2, abandoned start:** sending `Disconnected` to the HMI resets its CarPlay display state but does not tell the SAL manager to leave `Connecting`. The SAL `deviceDisconnected` message is therefore needed if a wireless control connection closes before SETUP. In the `Connecting` branch the manager tears down audio/video and returns to `Idle`. In the `Connected` branch it waits for normal session finalization and arms an approximately 25-second forced teardown. The observed USB path exercised the `Connected` branch; the wireless `Connecting` branch remained a disassembly-based prediction.

The SAL already has a `CarPlaySender` interface for `deviceDisconnected` and `requestStopIAP2Connection`. Its queue function is stored at `0x36feb4` after a one-time guard. The proposed library could construct its own sender against this queue, analogous to the independent HMI sender, and post messages to the manager thread.

**O3, manager access:** `ApplicationLinkManagerImpl::init` stores a pointer to a manager subobject in its singleton. Offline object layout analysis derived the manager base as `*(0x36fe60) − 0x300` when the stored pointer is non-null. That permits a guarded state read without a new constructor hook.

The planned fallback was: if HMI start never occurs, send `deviceDisconnected` and HMI `Disconnected`; if an established control connection ends without a finalization callback, send `deviceDisconnected`, wait for `Idle` for at most 30 seconds, then stop iAP2 and report HMI `Disconnected`. Exact callback addresses in this 5 December draft were corrected during later work; this report records the state-machine reasoning, not a validated vehicle hook location.
