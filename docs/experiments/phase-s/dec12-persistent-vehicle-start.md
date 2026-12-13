# 12 December: first persistent Wireless CarPlay start

**Performed:** 12 December 2026 on the Golf 7 Variant with P0254T. **Evidence:** read-only process and loaded-library checks, the two start-gate records, their dry decisions, and the driver's CarPlay check. This follows the [D0–D5 offline plan](d0-d5-persistent-operation-offline.md).

The first checked persistent S6u start selected the wireless-adapter extension and the SAL process with the combined CarPlay library. Both start watchers reported a stable run after their confirmation interval, and both consecutive-failure counters were zero. The driver confirmed that Wireless CarPlay worked. This moved the prototype beyond the earlier one-boot sessions: the paired services were selected by the persistent start configuration in this observed start.

The readback supports the selected processes and library for this run. It does not test the automatic lockout after failed starts, the response to a late process crash, recovery after the MIB sleeps or loses power, or multi-day operation. The MIB's observed startup number stayed the same across some restarts, so that number alone is not a reliable way to correlate starts. Later vehicle observations in the day are recorded separately in the [connection follow-up](dec12-connection-followup.md).

An [offline safety audit](dec12-recovery-and-diagnostics.md) tested further start-gate and update failure cases. Its later candidate changes must not be read as vehicle results from this first persistent start.
