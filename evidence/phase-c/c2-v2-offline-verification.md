# Phase C2 v2 — public source, private build verification

The public source was built offline on 6 December 2026 from the exact P0254 wireless-adapter executable used for the B1 mapping. Build environment: LLVM clang 23.1.7, Python with `pyelftools 0.32` and `capstone 5.0.3`, and the unchanged MIB STD2 WirelessBridge linker and patcher at commit `80e9e0cb7dd387e2fb97b7f142c7b941430209ff`.

| Variant | Hook count | Changed bytes in original file | Structural check | Build SHA-256 |
| --- | ---: | ---: | --- | --- |
| `probe` | 2 | 23 | Pass | `b51cc3dc38ec845e72c345c908404ad7acf1709f5c86ba09605fa95d82bf48d1` |
| `probe-v2` | 3 | 26 | Pass | `4f3db92bcd4a69aa65c83c95ab2d7deea79edc5dc840ec0e50e1dd2a5b1d7ef0` |
| `restore` | 2 | 23 | Pass | `5fa7ae28d264ea31e8a9f1e78fb1821e5bff805083ee9d3caba195e4434f2c7a` |

For all three variants, the independent verifier matched the original input hash, found one reused GNU-note program header with the QNX note preserved, confirmed hook destinations, bounded original-file changes to the header and selected hook words, confirmed extension calls against the P0254 profile, and checked the P0254 HIF parameter codes. The earlier `probe` and `restore` output hashes match the published B2 offline build. The private Phase C preparation tool also accepted `probe-v2` and produced `wa.probe` and `wa.restore` with checked manifests. The one-boot selection gate passed its dummy-executable host test.

These are checks of the reconstructed **public** source. The historical vehicle run used a separate private v2 build. No patched OEM executable or raw device log is in this repository.
