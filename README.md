# MST2 Wireless CarPlay

Independent research into adding adapter-free Wireless CarPlay to the USB-only MIB2 Standard (MST2) head unit in a 2016 Volkswagen Golf 7 Variant. The approach reuses its built-in Wi-Fi module, which supports hotspot and client modes.

## Tested platform

- Vehicle: 2016 Volkswagen Golf 7 Variant.
- Head unit: MIB2 Standard, part number `3Q0035846`.
- Software: `MST2_EU_VW_ZR_P0254T`, MU version `0254`.
- Starting point: wired CarPlay works; the head unit has a built-in Wi-Fi hotspot.

Scope: the vehicle and software version listed above.

## Status

This is ongoing interoperability research. A complete Wireless CarPlay session on the test head unit remains the project goal. The public research record follows the original stages from the starting state through the 5 December 2026 offline SAL-library build and one-boot selector. Bluetooth iAP2 authentication and Wi-Fi handoff reached the iPhone, G2c completed transient pairing with a Mac test receiver, and P1 relayed AirPlay control messages to the stock MIB receiver. The H1b wireless SETUP exposed a missing SAL initialization path and a head-unit restart. The Phase S source and QEMU checks address that path offline; no complete Wireless CarPlay session on the MIB had been demonstrated by this date.

## Safety

This project documents experimental work on one 2016 Golf 7 Variant with MIB2 Standard P0254T. Changes to infotainment software may interrupt CarPlay or other head-unit functions. Verify the exact hardware and software version, keep tested backups and a recovery path, and perform experiments with the vehicle parked. Work on equipment you own or are authorized to service. The [LICENSE](LICENSE) contains the warranty and liability terms.

## Research record

- [Research baseline](docs/baseline.md) — starting conditions recorded on 19 November 2026.
- [P0480 iAP2 evaluation, Phase 0](docs/experiments/p0480-iap2/phase-0.md) — read-only inventory and USB session reference, 19 November 2026.
- [P0480 iAP2 evaluation, Phase 1](docs/experiments/p0480-iap2/phase-1.md) — compatibility check with the newer driver across three USB sessions, 19 November 2026.
- [P0480 iAP2 evaluation, Phase 2](docs/experiments/p0480-iap2/phase-2.md) — Wi-Fi transport identification and configuration exchange, 19 November 2026.
- [Manual hotspot and Bonjour observation](docs/experiments/p0480-iap2/bonjour-observation.md) — network reachability and service discovery, 19 November 2026.
- [CarPlay Control API probe](docs/experiments/p0480-iap2/control-api-probe.md) — invitation response and receiver callbacks across USB and Wi-Fi, 19 November 2026.
- [P0480 iAP2 evaluation, Phase 2b](docs/experiments/p0480-iap2/phase-2b.md) — Bluetooth transport announcement and iOS connection updates, 19 November 2026.
- [Phase A1: Wi-Fi pairing gate](docs/experiments/phase-a/a1-wifi-pairing-gate.md) — invitation accepted, with no receiver callback in the test window, 19 November 2026.
- [Phase B1: P0254 wireless adapter profile](docs/experiments/phase-b/b1-wireless-adapter-profile.md) — static function, layout, and hook mapping, 19 November 2026.
- [Phase B2: offline Bluetooth probe](docs/experiments/phase-b/b2-bluetooth-prototype.md) — two-hook probe and restore variants, 19 November 2026.
- [Phase C0–C1: inactive start gate](docs/experiments/phase-c/c0-c1-start-gate.md) — original-state checks and one-boot selection path, 19 November 2026.
- [Phase C2 v1: first Bluetooth probe](docs/experiments/phase-c/c2-v1-bluetooth-probe.md) — module UUID command accepted and iPhone SPP connection observed at USB start, 19 November 2026.
- [Phase C2 v2: preserve SPP](docs/experiments/phase-c/c2-v2-preserve-spp.md) — SPP remained connected through the USB CarPlay handoff while the iPhone sent no observed SPP payload, 19 November 2026.
- [Phase C2 v3: retry and trace](docs/experiments/phase-c/c2-v3-retry-and-trace.md) — bounded detection and link-SYN sends were module-confirmed; no inbound SPP payload was observed, 19 November 2026.
- [Phase C2b: peer data-path check](docs/experiments/phase-c/c2b-peer-data-path.md) — Mac RFCOMM pre-check rejected; Xperia confirmed the probe's SPP transmit and receive path, 19–20 November 2026.
- [Phase W1: inactive WMM installation](docs/experiments/phase-w/w1-inactive-wmm-install.md) — AP-start hook prepared and staged while the original adapter remained selected, 20 November 2026.
- [Phase W2–W4: WMM capture](docs/experiments/phase-w/w2-w4-wmm-capture.md) — WMM appeared in AP frames and the iPhone sent QoS/HT data; the Golf downlink stayed legacy, 20 November 2026.
- [Phase W5: function check and return](docs/experiments/phase-w/w5-function-check-and-return.md) — hotspot internet, hands-free, and wired CarPlay worked during the WMM boot; a restart selected the original adapter, 20 November 2026.
- [W-to-D transition: Apple IE and Pi test boundary](docs/experiments/phase-d/bridge-from-w.md) — reference beacon difference, Pi IE transmission, and the saved-network autojoin limitation, 19–20 November 2026.
- [Phase D0–D1: bounded read-probe preparation](docs/experiments/phase-d/d0-d1-read-probe-preparation.md) — exact-image offline build and inactive installation of the five-window `adf0` probe, 20 November 2026.
- [Phase D2–D3: five reads and return to stock](docs/experiments/phase-d/d2-d3-read-result.md) — five Flash/RAM windows matched the image, then a restart selected the original adapter, 20 November 2026.
- [Phase O0: volatile Apple IE test plan](docs/experiments/phase-o/o0-volatile-ie-plan.md) — define the experiment, evidence limits, and offline gates before further vehicle tests, 20 November 2026.
- [Phase O1: AP template construction](docs/experiments/phase-o/o1-ap-template-path.md) — trace beacon and probe-response construction to the router message, 20 November 2026.
- [Phase O2: router entry candidate](docs/experiments/phase-o/o2-router-entry.md) — identify a single-word `HipReq` table entry for a potential volatile hook, 20 November 2026.
- [Phase O3–O4: RAM and cache constraints](docs/experiments/phase-o/o3-o4-memory-and-cache.md) — map a candidate RAM window and derive cache-aware access rules, 20 November 2026.
- [Phase E0 preparation: three-round read probe](docs/experiments/phase-e/e0-read-probe-preparation.md) — prepare the bounded L2 read list and its one-boot selection path, 20 November 2026.
- [Phase E0c–E0d: read result and return to stock](docs/experiments/phase-e/e0-vehicle-result.md) — confirm the cached/uncached mirror and router table, observe candidate RAM stability, then restart into the original adapter, 20 November 2026.
- [Phase E1 preparation: bounded RAM write probe](docs/experiments/phase-e/e1-write-probe-preparation.md) — prepare one-word write/readback/restoration checks and failure gates, 20 November 2026.
- [Phase E1c–E1d: write result and return to stock](docs/experiments/phase-e/e1-vehicle-result.md) — confirm one-word `adf4` writes and restoration, then identify the module-reset question, 20 November 2026.
- [Phase O8 preparation: read the module clock](docs/experiments/phase-o/o8-module-clock-preparation.md) — design and verify a read-only `SYSTIM` comparison across a button-triggered MIB restart, 20 November 2026.
- [Phase O8 T0–T1: preflight and inactive installation](docs/experiments/phase-o/o8-t0-t1-staging.md) — record two aborted uploads caused by asymmetric packet loss and the successful third staging attempt, 20 November 2026.
- [Phase O8 T2–T3: module clock and return to stock](docs/experiments/phase-o/o8-t2-t3-result.md) — measure a fresh module boot during the long-press MIB restart and verify the next start uses stock, 20 November 2026.
- [Phase E2 preparation: IE pre-handler in RAM](docs/experiments/phase-e/e2-offline-preparation.md) — build a 672-byte pre-handler and a bounded write-and-readback probe, 20 November 2026.
- [Phase E2a–E2b: preflight and inactive staging](docs/experiments/phase-e/e2-e2a-e2b-staging.md) — check large-packet transfer and stage the E2 copy while stock remains selected, 20 November 2026.
- [Phase E2c–E2d: RAM write and return to stock](docs/experiments/phase-e/e2c-e2d-result.md) — verify 168 word writes, delayed readback, unchanged router table, and stock selection after restart, 20 November 2026.
- [Phase E3 preparation: volatile router entry](docs/experiments/phase-e/e3-offline-preparation.md) — build a three-hook probe that redirects the AP template path for one boot, 21 November 2026.
- [Phase E3a–E3b: preflight and inactive staging](docs/experiments/phase-e/e3a-e3b-staging.md) — verify transfer conditions and stage the E3 copy while stock remains selected, 21 November 2026.
- [Phase E3c–E3d: Apple IE on air and return to stock](docs/experiments/phase-e/e3c-e3d-result.md) — confirm the IE in transmitted frames, observe the iPhone, and restart into the stock adapter, 21 November 2026.
- [After E3: find the Bluetooth iAP path](docs/experiments/phase-c/post-e3-bluetooth-bridge.md) — locate the iPhone's RFCOMM service and the Golf's outgoing SPP path, 21 November 2026.
- [Phase V4: outgoing SPP probe preparation](docs/experiments/phase-c/v4-offline-preparation.md) — build a bounded four-hook probe and verify its offline behavior, 21 November 2026.
- [Phase C2c: iPhone HCI preflight](docs/experiments/phase-c/c2c-iphone-hci-preflight.md) — check that a private diagnostic capture contains RFCOMM data under the stock adapter, 23 November 2026.
- [Phase V4 V0–V1: inactive staging](docs/experiments/phase-c/v4-v0-v1-staging.md) — check stock state and stage the V4 copy, 23 November 2026.
- [Phase V4 V2: module busy response](docs/experiments/phase-c/v4-v2-result-and-return.md) — observe three rejected outgoing SPP requests and the later stock state, 23 November 2026.
- [Phase V5: outgoing SPP substitution](docs/experiments/phase-c/v5-offline-preparation.md) — replace one message-profile request with a bounded SPP request, 23 November 2026.
- [Phase V5 V0–V1: inactive staging](docs/experiments/phase-c/v5-v0-v1-staging.md) — confirm the stock adapter and stage the V5 copy, 23 November 2026.
- [Phase V5 V2: Wireless iAP response](docs/experiments/phase-c/v5-v2-vehicle-result.md) — open RFCOMM channel 1 and receive the iPhone's iAP2 detection response twice, 23 November 2026.
- [Phase V5 V3: return to stock](docs/experiments/phase-c/v5-v3-return.md) — confirm the original adapter selected at the later V6 preflight, 23 November 2026.
- [Phase V6: Bluetooth iAP2 link preparation](docs/experiments/phase-c/v6-offline-preparation.md) — add bounded detection, SYN, SYN+ACK, and ACK stages, 23 November 2026.
- [Phase V6 V0–V1: inactive staging](docs/experiments/phase-c/v6-v0-v1-staging.md) — recover from a partial upload and stage the verified V6 copy, 23 November 2026.
- [Phase V6 V2: iAP2 link and identification request](docs/experiments/phase-c/v6-v2-vehicle-result.md) — confirm the link and observe `StartIdentification`, 23 November 2026.
- [Phase V6 V3: return to stock](docs/experiments/phase-c/v6-v3-return.md) — confirm the original adapter after a button restart, 23 November 2026.
- [Phase V7: Bluetooth identification plan](docs/experiments/phase-c/v7-identification-plan.md) — define the V7a identification test and the separate V7b MFi authentication gate, 23 November 2026.
- [Phase V7a: offline identification probe](docs/experiments/phase-c/v7a-offline-preparation.md) — build and verify a bounded `0x1D01` response over the Bluetooth iAP2 link, 23 November 2026.
- [Phase V7a V0–V1: inactive staging](docs/experiments/phase-c/v7a-v0-v1-staging.md) — confirm the stock state and stage the verified V7a copy without starting it, 23 November 2026.
- [Phase V7a V2: accepted Bluetooth identification](docs/experiments/phase-c/v7a-v2-identification-result.md) — observe `0x1D02` and the subsequent MFi certificate request, 23 November 2026.
- [Phase V7a V3: return to stock](docs/experiments/phase-c/v7a-v3-return.md) — confirm the original adapter after a button restart, 23 November 2026.
- [Phase V7b-1: offline coprocessor probe](docs/experiments/phase-c/v7b1-offline-preparation.md) — prepare a bounded read and synthetic signing test without sending MFi material to the iPhone, 23 November 2026.
- [Phase V7b-1 V0–V1: inactive staging](docs/experiments/phase-c/v7b1-v0-v1-staging.md) — confirm the original adapter and stage the verified coprocessor probe, 23 November 2026.
- [Phase V7b-1 V2: first device access](docs/experiments/phase-c/v7b1-v2-device-result.md) — observe bounded `EIO` on the first register transfer and a successful USB control, 23 November 2026.
- [Phase V7b-1 V3: return to stock](docs/experiments/phase-c/v7b1-v3-return.md) — confirm the original adapter, hands-free calling, and wired CarPlay after a button restart, 23 November 2026.
- [Phase V7b-1b: offline comparison probe](docs/experiments/phase-c/v7b1b-offline-preparation.md) — prepare the 50 kHz and same-boot USB-state comparison, 23 November 2026.
- [Phase V7b-1b V0–V1: inactive staging](docs/experiments/phase-c/v7b1b-v0-v1-staging.md) — confirm the original adapter and stage the comparison probe, 23 November 2026.
- [Phase V7b-1b V2a: 50 kHz comparison](docs/experiments/phase-c/v7b1b-v2a-speed-result.md) — observe `EIO` at both bus speeds without a USB device, 23 November 2026.
- [Phase V7b-1b V2b: same-boot USB control](docs/experiments/phase-c/v7b1b-v2b-usb-control.md) — confirm successful USB authentication while the later Bluetooth-side probe still returns `EIO`, 23 November 2026.
- [Phase V7b-1b V3: return to stock](docs/experiments/phase-c/v7b1b-v3-return.md) — confirm the original adapter selected after the comparison boot, 23 November 2026.
- [After V7b-1b: I²C call-form analysis](docs/experiments/phase-c/v7b1b-eio-call-form.md) — trace the first-transfer `EIO` to the register-selection request format, 23 November 2026.
- [Phase V7b-1c: combined register read](docs/experiments/phase-c/v7b1c-offline-preparation.md) — build and verify the corrected `SENDRECV` form offline, 23 November 2026.
- [Phase V7c: post-authentication handoff plan](docs/experiments/phase-c/v7c-handoff-plan.md) — define the Wi-Fi configuration and receiver-discovery questions before a vehicle run, 4 December 2026.
- [Phase V7b-2: offline Bluetooth authentication](docs/experiments/phase-c/v7b2-offline-preparation.md) — construct bounded certificate and fresh-challenge responses, 4 December 2026.
- [Phase V7c-1: offline Wi-Fi handoff prebuild](docs/experiments/phase-c/v7c1-offline-prebuild.md) — prepare the post-authentication messages with synthetic data before the V7b-2 vehicle run, 4 December 2026.
- [Phase V7b-2 V0–V1: inactive staging](docs/experiments/phase-c/v7b2-v0-v1-staging.md) — verify the stock adapter and stage the authentication probe without starting it, 5 December 2026.
- [Phase V7b-2 V2–V3: radio transfer result](docs/experiments/phase-c/v7b2-v2-v3-radio-result.md) — read the MFi certificate over Bluetooth, identify a second-chunk send-sequencing failure, and return to stock, 5 December 2026.
- [Phase V7b-2a: offline send sequencing](docs/experiments/phase-c/v7b2a-offline-sequencing.md) — wait for each radio confirmation before sending the next chunk, 5 December 2026.
- [Phase V7b-2a V0–V1: inactive staging](docs/experiments/phase-c/v7b2a-v0-v1-staging.md) — verify the stock adapter and stage the corrected copy, 5 December 2026.
- [Phase V7b-2a V2–V3: Bluetooth MFi authentication](docs/experiments/phase-c/v7b2a-v2-v3-authentication.md) — observe `AuthenticationSucceeded` and the iPhone's subsequent Wi-Fi configuration requests, then return to stock, 5 December 2026.
- [Phase V7c-1: offline post-authentication replay](docs/experiments/phase-c/v7c1-offline-replay.md) — serialize transfers and exercise the observed iPhone message order with synthetic data, 5 December 2026.
- [Phase V7c-1 V0–V1: inactive staging](docs/experiments/phase-c/v7c1-v0-v1-staging.md) — check the installed Wi-Fi configuration and stage the corrected probe, 5 December 2026.
- [Phase V7c-1 V2: CarPlay hotspot join](docs/experiments/phase-c/v7c1-v2-hotspot-and-pairing.md) — observe the autonomous iPhone join, control-service advertisement, and pairing request to a Mac test receiver, 5 December 2026.
- [Phase V7c-1 V3: return to stock](docs/experiments/phase-c/v7c1-v3-return.md) — verify the original adapter and normal wired CarPlay after the one-boot probe, 5 December 2026.
- [Phase V7c-1: iOS sysdiagnose](docs/experiments/phase-c/v7c1-ios-sysdiagnose.md) — locate the stock receiver's `Unsupported` rejection during iPhone-led discovery, 5 December 2026.
- [Phase G: same-identity receiver counterprobe](docs/experiments/phase-g/g-counterprobe-plan.md) — prepare a Mac comparison of stock and pairing-capable receiver descriptions, 5 December 2026.
- [Phase G: transient pairing counterparty](docs/experiments/phase-g/g-pairing-counterparty.md) — implement and independently test M1–M4 and encrypted control-channel decoding offline, 5 December 2026.
- [Phase G: receiver feature analysis](docs/experiments/phase-g/receiver-feature-analysis.md) — trace stock Bonjour features, missing pairing support, and candidate preload hooks, 5 December 2026.
- [Phase G: QNX preload feasibility](docs/experiments/phase-g/qnx-preload-feasibility.md) — build a generic QNX ARM `.so` with clang/lld and map receiver hook points offline, 5 December 2026.
- [Phase G: QNX preload runtime check](docs/experiments/phase-g/qnx-preload-runtime.md) — confirm the generic constructor, symbol override, and `RTLD_NEXT` in an isolated QNX 6.5 QEMU guest, 5 December 2026.
- [Phase G0–G1: stock check and one-boot activation](docs/experiments/phase-g/g0-g1-staging.md) — verify the original adapter and start the prepared V7c-1 probe, 5 December 2026.
- [Phase G2a: no connection without invitation](docs/experiments/phase-g/g2a-no-connection.md) — observe hotspot association without a request to the pairing-capable Mac receiver, 5 December 2026.
- [Phase G2a: iOS sysdiagnose](docs/experiments/phase-g/g2a-ios-sysdiagnose.md) — confirm endpoint acceptance while finding no pending autoconnect, 5 December 2026.
- [Phase G2c: transient pairing over WLAN](docs/experiments/phase-g/g2c-transient-pairing.md) — observe M1–M4 and decrypt the first `/auth-setup` request on the Mac receiver, 5 December 2026.
- [Phase G2b: ambiguous no-pairing-bits control](docs/experiments/phase-g/g2b-ambiguous-control.md) — record that the iPhone still requested pairing under the reused device identity, 5 December 2026.
- [Phase G2c/G2b: iOS endpoint reuse](docs/experiments/phase-g/g2b-g2c-ios-sysdiagnose.md) — confirm the stale-control explanation and observe `/pair-setup` reaching the stock MIB receiver, 5 December 2026.
- [Phase G3: return to stock](docs/experiments/phase-g/g3-return.md) — verify the original adapter and normal wired CarPlay after the G probe, 5 December 2026.
- [Phase P: pairing-library and Mac-relay plan](docs/experiments/phase-p/pairing-library-plan.md) — define offline, relay, library, and staged vehicle paths after G, 5 December 2026.
- [Phase P0: socket path and crypto core](docs/experiments/phase-p/p0-crypto-core.md) — trace nonblocking receiver I/O and build a tested SRP/ChaCha core for host and QNX offline, 5 December 2026.
- [Phase F3: USB pairing-bit behavior](docs/experiments/phase-f/f3-usb-pairing-bits.md) — observe iOS selecting transient pairing over USB when the test receiver advertises it, 5 December 2026.
- [Phase P1: Mac relay and test plan](docs/experiments/phase-p/p1-relay-offline-plan.md) — build and test plaintext relay to the stock receiver before vehicle trials, 5 December 2026.
- [Phase P1 H0–H1: stock receiver through RECORD](docs/experiments/phase-p/p1-h0-h1-relay-result.md) — verify MFi-SAP, first SETUP, `/info`, and RECORD over the Mac relay before an immediate iPhone teardown, 5 December 2026.
- [Phase P1 H1: missing HID devices](docs/experiments/phase-p/p1-h1-ios-hid.md) — locate the iOS activation failure after RECORD and form the H1b timing hypothesis, 5 December 2026.
- [Phase P1 H1b: MIB restart after SETUP](docs/experiments/phase-p/p1-h1b-mib-restart.md) — observe the restart even after HID teardown and pause further relay runs for read-only diagnosis, 5 December 2026.
- [Phase P1 H1b: SAL crash cause](docs/experiments/phase-p/p1-h1b-crash-cause.md) — trace the SETUP crash to a null service object in `carPlayCreated`, 5 December 2026.
- [Phase F9: SAL USB initialization dependency](docs/experiments/phase-s/f9-sal-usb-initialization.md) — identify the USB-only service creation and compare S1–S3 ways to prepare a wireless session, 5 December 2026.
- [Phase S1: SAL message path and guard design](docs/experiments/phase-s/s1-sal-message-path.md) — trace manager-thread initialization and draft a null-pointer guard, 5 December 2026.
- [Phase S1: QNX runtime text patch](docs/experiments/phase-s/s1-qnx-runtime-patch.md) — compare three process-local patch methods in QNX 6.5 QEMU, 5 December 2026.
- [Phase S1: HMI start trigger](docs/experiments/phase-s/s1-hmi-start-trigger.md) — identify the USB Connected → startService sequence and three wireless startup routes, 5 December 2026.
- [Phase S1: HMI route A](docs/experiments/phase-s/s1-hmi-route-a.md) — determine that Connected triggers HMI configuration without a device-ID lookup, 5 December 2026.
- [Phase S1: HMI sender queue](docs/experiments/phase-s/s1-hmi-queue.md) — identify the shared worker queue and remove the proposed constructor hook, 5 December 2026.
- [Phase S1: wireless teardown](docs/experiments/phase-s/s1-wireless-teardown.md) — identify missing HMI and iAP2 cleanup, with a later correction to the candidate hook address, 5 December 2026.
- [Phase S1: fixed iAP2 endpoint](docs/experiments/phase-s/s1-iap2-service-path.md) — distinguish the mm-ipod service path from the HMI device ID, 5 December 2026.
- [Phase S: S0–S7 library plan](docs/experiments/phase-s/s0-s7-library-plan.md) — stage SAL integration before native pairing, with separate read-only and one-boot gates, 5 December 2026.
- [Phase S O1/O4: USB and iAP2 checks](docs/experiments/phase-s/s-o1-o4-usb-and-connect.md) — trace immediate missing-endpoint failure and define USB ownership checks, 5 December 2026.
- [Phase S O2/O3: manager reset and access](docs/experiments/phase-s/s-o2-o3-manager-reset.md) — map abandoned-start recovery and the manager state pointer, 5 December 2026.
- [Phase S O5: optional Started status](docs/experiments/phase-s/s-o5-started-display.md) — separate session startup from HMI display and recent-device persistence, 5 December 2026.
- [Phase S: first offline SAL library](docs/experiments/phase-s/s-offline-library-build.md) — build the guarded SAL prototype and verify host, static, and QEMU simulations, 5 December 2026.
- [Phase S: one-boot SAL selector](docs/experiments/phase-s/s-install-gate-offline.md) — prepare inactive configuration variants and test the stock fallback, 5 December 2026.

The [public log-analysis tool](tools/README.md) summarizes selected iAP2 events from locally captured logs.

## Prior work and acknowledgements

- [MIB STD2 Toolbox](https://github.com/olli991/mib-std2-pq-zr-toolbox) by Olli and contributors was used as a research and diagnostic tool. Its code and MIT license remain with the upstream project.
- [mib-std2-wirelessbridge](https://github.com/kkrvch/mib-std2-wirelessbridge) by its contributors provided a read-only collector and technical starting points for private prototypes. The published B1 profile, B2 Bluetooth source, and C start gate adapt parts of that project; the [upstream MIT notice](third_party/mib-std2-wirelessbridge-LICENSE) accompanies them. Other private prototype code is also derived from that project. Future publications of derived code will preserve the upstream copyright notices and MIT license rights.
- [Monocypher](https://monocypher.org/) was used in a private cryptographic prototype under its own BSD-2-Clause/CC0 terms.

Research, prototype code, and documentation were developed with assistance from **Claude Opus 5.5** and **GPT-6 Sol**. Experimental results are identified separately from hypotheses and untested implementations.

## License and independence

Original material in this repository is offered under the [PolyForm Noncommercial License 1.0.0](LICENSE). Noncommercial use, modification, and sharing are permitted under its terms. Commercial use requires separate permission from the copyright holder. Third-party components and Volkswagen, Apple, and QNX software retain their respective rights and licenses.

This independent project is maintained by Jan Leon. Product names identify the systems under study.
