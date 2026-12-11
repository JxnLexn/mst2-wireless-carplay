# Phase V7c-1 — replay the observed post-authentication messages

- **Historical preparation:** 5 December 2026, after [V7b-2a authentication](v7b2a-v2-v3-authentication.md)
- **Status at this point:** corrected and verified offline; no V7c-1 vehicle run yet

The V7c-1 prebuild had been prepared before the V7b-2a vehicle result. This revision brought its send path in line with V7b-2a: each radio transfer waits for the module's confirmation. It also added a synthetic replay of the exact **message order** observed after `0xAA05`: `0x4E0C`, `0x5702`, `0x4E0B`, `0x4E0A`, `0x4E0D`, `0x4E09`, and a second `0x5702`. The replay uses synthetic payload values; it does not contain vehicle credentials or an OEM certificate.

The expected response sequence was `0x4E01` after `0xAA05`, `0x4E03` once `0x4E01` was acknowledged, then `0x5703` once `0x4E03` was acknowledged. The second `0x5702` receives another `0x5703`. All radio transfers are confirmed in the host fixture, none is rejected, and the log omits the SSID and passphrase. The historical offline suite passed **196/196** checks. The [public suite](../../../tools/README.md#phase-v7c-1-offline-wi-fi-handoff-prebuild) now passes the same 196 checks against the corrected V7c-1 source. A private P0254T build passes the structural verifier with four reviewed hooks.

The next historical step was a read-only configuration check followed by inactive staging. The replay did not establish how the iPhone would behave on the real hotspot.
