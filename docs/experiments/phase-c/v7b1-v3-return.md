# Phase V7b-1 V3 — return to the original adapter

- **Historical vehicle check:** 23 November 2026
- **Previous result:** [bounded device-access failure and USB control](v7b1-v2-device-result.md)

After the V2 run, a button restart selected the original wireless adapter from its original path. The read-only status check found no `armed` marker and no new V7b-1 probe lines. The recorded staged-copy start list remained at 17 entries; its last entry belonged to V2. The V7b-1 file was still present but inactive.

The user checked hands-free calling and wired CarPlay after the restart; both worked normally. The USB authentication path had also completed successfully during V2. This confirmed the one-boot return path and narrowed the unresolved issue to the probe's device-access sequence rather than a persistent loss of the original CarPlay function.
