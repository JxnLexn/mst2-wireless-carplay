# Phase V7c-1 V0–V1 — stage the Wi-Fi handoff probe

- **Historical vehicle preparation:** 5 December 2026
- **Starting point:** [V7c-1 offline replay](v7c1-offline-replay.md)

The read-only V0 check found the original wireless adapter running and no `armed` marker. The installed iAP2 configuration still had the previously tested `[WiFi]` section, so the planned Bluetooth response could use the unit's own hotspot settings.

After separate V1 approval, the historical runner replaced the inactive V7b-2a file with the corrected V7c-1 probe. The staged file's hash began `be9fd79c`. The original adapter continued running; V7c-1 had not started. The [public file-set generator](../../../tools/README.md#phase-c0c1-inactive-start-gate) accepts a locally built `probe-v7c1` artifact and writes an inactive private set outside the repository. It does not activate the probe on a vehicle.
