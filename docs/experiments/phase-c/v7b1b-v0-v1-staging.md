# Phase V7b-1b V0–V1 — stage the comparison probe

- **Historical vehicle preparation:** 23 November 2026
- **Starting point:** [V7b-1 returned to stock](v7b1-v3-return.md)

The read-only V0 check found the original wireless adapter running from its original path, no `armed` marker, and no new probe lines. The inactive file was still the previous V7b-1 build.

After the separate V1 approval, the historical runner replaced that inactive copy with the locally verified V7b-1b build. Upload, SHA-256 verification, and rename completed. The historical staged file was 1,099,847 bytes, with a hash beginning `ca45cdb8`. The original adapter continued running and no `armed` marker was present. The comparison probe had not started at this point.

The [public offline reconstruction](v7b1b-offline-preparation.md) yields different private executable bytes. No patched OEM binary or installed configuration is published here.
