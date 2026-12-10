# Phase V6 V3 — original adapter after restart

- **Confirmed:** 23 November 2026, after the V6 vehicle run
- **Result:** original WA selected, with no `armed` marker or probe log lines

The user restarted the MIB with its power button. A subsequent status check showed the original wireless adapter running from its stock path. The V6 staging copy remained present but inactive, and no `WCP_BT` lines appeared in the observed startup log. This closed the one-boot V6 test. The status check did not separately exercise every vehicle feature after the restart.
