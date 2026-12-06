# Phase C2 v3 — public source, private build verification

The public source was built offline on 6 December 2026 from the exact P0254 wireless-adapter executable used for the earlier profile mapping. Build environment: LLVM clang 23.1.7, Python with `pyelftools 0.32` and `capstone 5.0.3`, and the unchanged MIB STD2 WirelessBridge linker and patcher at commit `80e9e0cb7dd387e2fb97b7f142c7b941430209ff`.

| Variant | Hook count | Changed bytes in original file | Structural check | Build SHA-256 |
| --- | ---: | ---: | --- | --- |
| `probe` | 2 | 23 | Pass | `b51cc3dc38ec845e72c345c908404ad7acf1709f5c86ba09605fa95d82bf48d1` |
| `probe-v2` | 3 | 26 | Pass | `4f3db92bcd4a69aa65c83c95ab2d7deea79edc5dc840ec0e50e1dd2a5b1d7ef0` |
| `probe-v3` | 3 | 26 | Pass | `26331313131599dba64104a5da3f0dc211a5f821c69e4e7fc8c8f19bdfd0f5c9` |
| `restore` | 2 | 23 | Pass | `5fa7ae28d264ea31e8a9f1e78fb1821e5bff805083ee9d3caba195e4434f2c7a` |

The verifier matched the original input hash, confirmed one reused GNU-note program header and the preserved QNX note, checked each hook target and original-file change, checked direct and absolute references against the P0254 profile, and confirmed the P0254 HIF parameter codes. The v3 profile additionally verified the `ftime` import against the recorded P0254 PLT address. The 29-byte link SYN had a zero modulo-256 checksum in both its nine-byte header and the remainder. The older `probe`, `probe-v2`, and `restore` binary hashes stayed unchanged.

The private Phase C preparation tool accepted `probe-v3` and produced `wa.probe` matching its build manifest. The one-boot selection gate passed its dummy-executable host test. These are checks of the reconstructed **public** source. The historical vehicle run used a separate private v3 build. No patched OEM executable or raw device log is in this repository.
