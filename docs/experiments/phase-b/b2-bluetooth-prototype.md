# Phase B2 — offline Bluetooth probe and restore variants

- **Performed:** 19 November 2026, offline
- **Input:** the exact P0254 wireless adapter executable mapped in [B1](b1-wireless-adapter-profile.md)
- **Result:** two offline variants with checked constructor and receive hooks

B1 mapped the P0254 `wirelessadapter.main` functions and HIF parameter codes. B2 used that map to build a small Bluetooth extension for a copy of the executable. The work in this phase consisted of compilation, linking, and static checks on the Mac; the vehicle test belongs to Phase C.

## Historical B2 design

The `probe` variant registered the module commands for changing the SPP service UUID (`0x6205`), sending SPP data (`0x6200`), receiving SPP data (`0x6300`), and flow information (`0x6302`). After `BT_APPL_APP_INIT` it requested the iAP2 accessory UUID for SPP instance 0. On a reported SPP connection it sent one iAP2 detection sequence, `FF 55 02 00 EE 10`. It logged at most 48 bytes of each received packet as hexadecimal, without logging the peer's Bluetooth address. The `restore` variant requested the original SPP UUID `0x1101` after initialization.

Both variants used two call-site hooks: `0x167de0` redirected the constructor's callback registration through a trampoline that first called the stock function; `0x1679d4` redirected `ParseMessage` through a function that called the stock parser with all five arguments and returned its result. The request schemas used P0254's `17, 13 data` type codes.

The historical build used freestanding ARM clang 22.1.8 and the unmodified linker and patcher from [MIB STD2 WirelessBridge](https://github.com/kkrvch/mib-std2-wirelessbridge/tree/80e9e0cb7dd387e2fb97b7f142c7b941430209ff). The private B2 record lists extension sizes of 2,957 bytes for `probe` and 1,338 bytes for `restore`. Its independent static check found 23 changed bytes in the original-file region, limited to a reused GNU-note program header and the two hook words. The added segment began at `0x207000`; the QNX note remained present. The original executable and patched copies are not published.

## Public B2 reconstruction

The earliest retained source file already included later C-phase changes. The published [C source](../../../tools/wcp-bt/wcp_bt.c) reconstructs the B2 behavior above, omitting the later disconnect detour, repeated link packets, and HIF trace. It is a functional research reconstruction, **not a byte-identical copy of the historical B2 source or build**. The [offline builder and verifier](../../../tools/README.md#phase-b2-offline-bluetooth-prototype) require a user-supplied P0254 executable and the pinned upstream checkout. Their generated copies stay in a private output directory.

The reconstruction was built offline with clang 23.1.7. The extensions measured 2,802 bytes (`probe`) and 1,326 bytes (`restore`). Both passed the independent verifier: exactly the expected header and two hook words changed in the original-file region; each hook reached its linked extension symbol; direct branches and absolute references stayed within the extension or the B1 profile; the HIF schemas used the P0254 type codes. The [selected verification record](../../../evidence/phase-b/b2-offline-verification.md) contains the result without firmware bytes or private paths.

## What B2 established

B2 established that a small extension could be compiled and inserted into a copy of this exact P0254 executable while preserving the original image outside the planned header and hook locations. Module acceptance of `0x6205`, the phone's SPP response, and the installation and recovery path were questions for later phases. The `restore` mode addressed the then-open possibility that a changed service UUID could persist in the module.

The C source adapts portions of the upstream HIF interface and registration pattern. The upstream [MIT copyright and permission notice](../../../third_party/mib-std2-wirelessbridge-LICENSE) accompanies it; this project's original additions use the repository license.
