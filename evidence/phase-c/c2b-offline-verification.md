# Phase C2b — public peer-tool build verification

The translated public sources were built offline on 6 December 2026. Their output directories were outside the repository and held only local test artifacts.

| Tool | Local check | Result |
| --- | --- | --- |
| Android peer | `javac 21.0.1`, Android API 19 platform, Android build-tools 34.0.0; APK signed with a freshly generated local test key | Build completed; `apksigner verify` passed for Android 19 |
| macOS peer | Apple Swift 6.4.2, `IOBluetooth`; app built and ad hoc signed | Build completed; `codesign --verify` passed |

The Android APK and its private signing key, the macOS app, and all build caches remained outside the public checkout. Neither rebuilt peer was run against the vehicle during this publication work. The vehicle observations in the [C2b report](../../docs/experiments/phase-c/c2b-peer-data-path.md) are from the approved historical runs with the earlier private tools.
