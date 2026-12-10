# Phase V6 V0–V1 — stock preflight and inactive staging

- **Performed:** 23 November 2026, with separate user approval
- **Result:** V6 copy staged and inactive; original WA continued running

V0 followed a button-triggered MIB restart and showed the original WA running, no one-boot `armed` marker, and no probe log lines. This also confirmed V5's return to stock.

The first V1 upload timed out after a partial transfer. It left only an incomplete temporary `.new` file; the active staging slot still contained V5 and the running WA was still the original. A subsequent connectivity check found no packet loss at the tested sizes. The second V1 attempt completed upload, SHA-256 verification, and rename to the V6 staging slot. The WA stayed on the original path with no `armed` marker. The private transfer files and patched executable remain outside this repository.

Activation and observation happened later under separate V2 approval.
