# Phase V5 V3 — original adapter after restart

- **Confirmed:** 23 November 2026, at the preflight for V6 staging
- **Result:** original WA selected, no `armed` marker and no V5 probe lines

V5 was a one-boot probe. Its V2 report recorded that the probe would remain active until the next MIB restart. The later V6 V0/V1 preflight recorded that restart and checked the running state: the original WA had started from its stock path, the one-boot marker was absent, and no `WCP_BT` probe lines appeared. This closes the V5 return stage using the next preflight's evidence.

That preflight also encountered a separate FTP timeout while attempting to stage V6. The partial upload remained under a temporary `.new` name, leaving the V5 staging copy unchanged at that point. The transfer issue belongs to the later V6 stage; it did not alter the observed stock WA selection.
