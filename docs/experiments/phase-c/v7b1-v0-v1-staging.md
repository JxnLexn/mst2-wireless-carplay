# Phase V7b-1 V0–V1 — preflight and inactive staging

- **Historical vehicle preparation:** 23 November 2026
- **Starting point:** [V7a returned to the original adapter](v7a-v3-return.md)

The V0 read-only status check found the original wireless adapter running from its original path, no one-boot `armed` marker, and no new probe log lines. The installed `iap2.cfg` matched the expected Phase 2b configuration. The staged probe at this point was the earlier V7a copy.

After the separate V1 approval, the historical runner replaced that inactive copy with the locally verified V7b-1 build. The upload, SHA-256 check, and final rename completed. The historical staged file was 1,098,427 bytes and had a hash beginning `c2332a96`. The follow-up status check still found the original adapter running, with no `armed` marker. V7b-1 had not yet run on the vehicle.

The [public offline reconstruction](v7b1-offline-preparation.md) produces a different private executable. Neither that executable nor the installed configuration is included in this repository.
