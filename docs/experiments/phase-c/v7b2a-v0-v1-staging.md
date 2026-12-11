# Phase V7b-2a V0–V1 — stage the serialized probe

- **Historical vehicle preparation:** 5 December 2026
- **Starting point:** [V7b-2a offline correction](v7b2a-offline-sequencing.md)

The read-only V0 check showed the original wireless adapter running and no `armed` marker. The inactive file was V7b-2, the build that had exposed the second-chunk rejection.

After separate V1 approval, the historical runner replaced that inactive copy with V7b-2a, verified its hash, and checked that the original adapter was still running. The historical staged file was 1,107,854 bytes, with a hash beginning `5d835ac8`. No probe boot had occurred at this point.

The public [private file-set generator](../../../tools/README.md#phase-c0c1-inactive-start-gate) now accepts `--probe-mode probe-v7b2a` for a user-supplied local build. It prepares files only; it does not install or activate them on a head unit.
