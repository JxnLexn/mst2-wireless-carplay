# Phase B1 — P0254 wireless adapter profile

- **Performed:** 19 November 2026, offline
- **Input:** P0254 `tsd.mibstd2.system.wirelessadapter.main`, SHA-256 `337a0e7b17a28d6c0c35335cc6e33618816afa0f6df8250a0cef0c490d5c720e`
- **Result:** function, layout, and hook mapping for this exact executable

[Phase A1](../phase-a/a1-wifi-pairing-gate.md) ended before receiver pairing. Phase B1 prepared the Bluetooth side by mapping the P0254 wireless adapter executable against the [P0480 reference profile](https://github.com/kkrvch/mib-std2-wirelessbridge/blob/80e9e0cb7dd387e2fb97b7f142c7b941430209ff/profiles/p0480t-cpu.json) from MIB STD2 WirelessBridge. This was static analysis of local firmware copies. The executable is not included in this repository.

## Method

The P0480 executable used for comparison matched the upstream profile's SHA-256 value, `7e1893e0bdd87fbc25b419668db7cfc2facac9a95414cdc9ceafe88f75fa5ba9`. Functions were matched using strings, call sites, and function size. The resulting P0254 addresses were checked against function boundaries and ARM `BL` instructions in the P0254 executable. The [B1 profile](../../../tools/profiles/p0254t-wa.json) records the mapping; the [read-only verifier](../../../tools/verify_wa_profile.py) repeats the hash, boundary, and branch-target checks on a reader-supplied copy.

## Findings

| Function or role | P0254 address |
| --- | --- |
| `RegisterCmd` | `0x176094` |
| `UpdateCmd` | `0x174650` |
| `RegisterHandler` | `0x175f00` |
| `BuildAndQueueMessage` | `0x1797fc` |
| Logger | `0x1201e8` |
| Callback registration | `0x16697c` |
| `ParseMessage` | `0x1737e4` |
| Stock authorization handler | `0x16ad44` |

The profile also records seven checked call sites, including the constructor callback registration at `0x167de0`, `ParseMessage` at `0x1679d4`, two `ipc::wait` calls, two destructor logger calls, and authorization handler registration at `0x166cd0`. The observed object layout places the `HifLib` pointer at `HifHandler+0x14` and its ASIP byte at `HifLib+0x15`; parameter entries are eight bytes wide, with a 16-bit size at offset `+4`.

The important version difference is in the HIF parameter type codes. An upstream P0480 schema using `(1 index, 18, 14 record)` corresponds to `(1 index, 17, 13 record)` on P0254. P0254's raw-data type check uses `0xb`, compared with `0xc` on P0480. Reusing the P0480 schema unchanged would encode messages with the wrong types.

P0254 registers 234 host-interface opcodes and P0480 registers 241. The existing P0254 registrations do not occupy the `0x6000–0x63FF` range used by the upstream SPP commands. The [selected verification output](../../../evidence/phase-b/b1-verification.txt) records the offline check of the exact P0254 executable.

## Scope and next step

B1 establishes a static profile for one firmware hash. Whether the module accepts the UUID and SPP commands was left for the later Bluetooth probe. Phase B2 used this mapping to build an offline prototype; its code and checks form a separate publication step.

The profile adapts the upstream MIT-licensed P0480 profile's structure and selected hook mappings. The upstream [copyright and permission notice](../../../third_party/mib-std2-wirelessbridge-LICENSE) is included with the published profile. The P0254 addresses and schema correction come from this project's static analysis.
