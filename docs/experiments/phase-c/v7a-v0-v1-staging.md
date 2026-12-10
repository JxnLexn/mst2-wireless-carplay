# Phase V7a V0–V1 — preflight and inactive staging

- **Historical vehicle run:** 23 November 2026
- **Starting point:** [V6 returned to stock](v6-v3-return.md)
- **Next step:** [V7a V2 observation](v7a-v2-identification-result.md)

## V0: read-only preflight

The recorded status check found the original wireless adapter running from its original path, no one-boot `armed` marker, and no new `WCP_BT` lines. The installed `iap2.cfg` matched the expected Phase 2b configuration. These checks established the state before replacing the inactive probe copy.

## V1: stage the probe

After the separate V1 approval, the historical runner replaced the inactive V6 `wa.probe` copy with the locally verified V7a copy. The upload, SHA-256 verification, and final rename completed. The historical staged file was 1,093,441 bytes; its hash began `2f638aba`. A subsequent status check still found the original adapter running, with no `armed` marker. The probe was available for a later one-boot selection and had not been started at this stage.

The public V7a builder produces a different private binary from the same documented behavior. Its hash is not an identifier for the historical vehicle copy. The [offline report](v7a-offline-preparation.md) and [verification record](../../../evidence/phase-c/v7a-offline-verification.md) describe that reconstruction separately. Raw configuration, access details, and upload logs remain outside this repository.
