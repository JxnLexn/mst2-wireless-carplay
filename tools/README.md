# Research tools

## Phase B1: offline wireless adapter profile check

`profiles/p0254t-wa.json` records the B1 mapping of the P0254 wireless adapter executable. `verify_wa_profile.py` checks a user-supplied copy of that exact executable: SHA-256, ELF/ARM layout, function starts in `.ARM.exidx`, and the seven recorded `BL` hook targets. It reads the file without changing it and needs only Python's standard library.

```sh
python3 tools/verify_wa_profile.py \
  tools/profiles/p0254t-wa.json \
  /path/to/your/tsd.mibstd2.system.wirelessadapter.main
```

The binary and any device logs stay outside this repository. A different firmware hash is rejected before address checks. The [B1 report](../docs/experiments/phase-b/b1-wireless-adapter-profile.md) explains the mapping and its limits. The profile adapts the structure and selected hook mappings of the [MIT-licensed upstream P0480 profile](https://github.com/kkrvch/mib-std2-wirelessbridge/blob/80e9e0cb7dd387e2fb97b7f142c7b941430209ff/profiles/p0480t-cpu.json); its [copyright and permission notice](../third_party/mib-std2-wirelessbridge-LICENSE) is included here. Original P0254 findings are covered by this repository's license.

## Phase B2: offline Bluetooth prototype

`wcp-bt/wcp_bt.c` contains the two-hook `probe` and `restore` variants, the three-hook C2 `probe-v2` and `probe-v3` variants, and the four-hook V4–V6 `probe-v4`, `probe-v5`, and `probe-v6` variants. V7a has its own source, `wcp-bt/wcp_bt_v7a.c`. The public source reconstructs the documented B2, C2 v2/v3, V4–V6, and V7a behavior from retained prototypes; its compiled bytes differ from the historical vehicle binaries. `wcp-bt/build.py` builds a private patched copy from a user-supplied executable. It uses the unchanged upstream linker and patcher from MIB STD2 WirelessBridge commit `80e9e0cb7dd387e2fb97b7f142c7b941430209ff`. `wcp-bt/verify_patch.py` independently checks the program headers, original-byte changes, hook targets, extension calls, and HIF schema.

The tested offline environment used Python with `pyelftools 0.32` and `capstone 5.0.3`, plus LLVM clang 23.1.7. Supply your own exact P0254 executable and a checkout of the pinned upstream commit. Choose a private output directory outside this repository:

```sh
python3 tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/private-b2-output --mode both

python3 tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/private-b2-output/probe
python3 tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/private-b2-output/restore
```

The builder creates output files with owner-only permissions and refuses an output directory inside the repository. The output contains proprietary executable bytes. The source and tools perform offline preparation and verification; the [B2 report](../docs/experiments/phase-b/b2-bluetooth-prototype.md) records the historical and reconstructed results separately. The C source retains the upstream attribution and MIT notice for adapted portions; original additions follow the repository license.

For the [C2 v2 experiment](../docs/experiments/phase-c/c2-v2-preserve-spp.md), choose `--mode probe-v2`; for [C2 v3](../docs/experiments/phase-c/c2-v3-retry-and-trace.md), choose `--mode probe-v3`. Verify the resulting directory with `verify_patch.py`. `--mode all` builds `probe`, `probe-v2`, `probe-v3`, and `restore` in separate directories. The v2 and v3 builds use their own P0254 profiles: [v2](profiles/p0254t-wa-c2v2.json) and [v3](profiles/p0254t-wa-c2v3.json). The earlier variants continue to use the B1 profile. The v3 profile verifies the `ftime` import used for bounded retries. To prepare an offline Phase C file set with v3, supply a build output containing both `probe-v3` and `restore` and pass `--probe-mode probe-v3` to `make_install.py`.

## Phase V7a: Bluetooth iAP2 identification

[`wcp-bt/wcp_bt_v7a.c`](wcp-bt/wcp_bt_v7a.c) reads selected fields from the installed `iap2.cfg` at runtime, constructs `IdentificationInformation` (`0x1D01`) for the active Bluetooth link, and observes `IdentificationAccepted` (`0x1D02`) or a rejection. It acknowledges a later certificate request (`0xAA00`) without providing a certificate. No vehicle address, Wi-Fi password, or MFi material is embedded in the public source. The offline host uses synthetic configuration values and independently decodes the emitted TLVs.

```sh
python3 tools/wcp-bt/test_bt7a.py
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-v7a-build --mode probe-v7a
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/new-private-v7a-build/probe-v7a
```

The [V7a preparation report](../docs/experiments/phase-c/v7a-offline-preparation.md) distinguishes the reconstructed offline build from the historical vehicle artifact. For an inactive Phase C file set, include a separately built `restore` artifact and select `--probe-mode probe-v7a` in `make_install.py`. Building and verifying files offline does not arm a probe or change a vehicle.

## Phase V7b-1: bounded MFi device probe

[`wcp-bt/wcp_bt_v7b1.c`](wcp-bt/wcp_bt_v7b1.c) adds a bounded, single-run test of the MFi coprocessor device to the V7a Bluetooth identification path. It reads a certificate and asks the chip to sign a **synthetic public challenge**, but keeps both results in probe memory. It sends no certificate or signature to the iPhone. The host fixture emulates the device using synthetic bytes and checks the nine-step register sequence, lock/unlock, retry limits, timeout, failure paths, and log minimization.

```sh
python3 tools/wcp-bt/test_bt7b1.py
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-v7b1-build --mode probe-v7b1
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/new-private-v7b1-build/probe-v7b1
```

The [historical preparation report](../docs/experiments/phase-c/v7b1-offline-preparation.md) records the distinct original artifact. The public builder creates a new private copy with a different hash. An inactive installation file set can be prepared with `make_install.py --probe-mode probe-v7b1` and a separately built `restore` artifact. No device connection or vehicle change occurs during the build and host tests.

## Phase V7b-1b: bus-speed comparison

[`wcp-bt/wcp_bt_v7b1b.c`](wcp-bt/wcp_bt_v7b1b.c) keeps the V7b-1 identification and synthetic MFi test. When a short register preflight fails, it can set the I²C bus speed to 50 kHz and retry the bounded sequence. It allows at most three device tests per adapter start, each tied to its own Bluetooth SPP session. The source and synthetic host contain no OEM certificate, signature, or vehicle identity.

```sh
python3 tools/wcp-bt/test_bt7b1b.py
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-v7b1b-build --mode probe-v7b1b
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/new-private-v7b1b-build/probe-v7b1b
```

The host test covers 143 synthetic checks, including a chip that responds only after the speed change, an unsuccessful speed command, and the three-run limit. [V7b-1b's offline report](../docs/experiments/phase-c/v7b1b-offline-preparation.md) identifies the historical artifact separately. For a private inactive file set, select `--probe-mode probe-v7b1b` in `make_install.py` and supply a separately built `restore` artifact.

## Phase V7b-1c: combined register read

[`wcp-bt/wcp_bt_v7b1c.c`](wcp-bt/wcp_bt_v7b1c.c) corrects the device read form identified by the [I²C bridge analysis](../docs/experiments/phase-c/v7b1b-eio-call-form.md). It uses `DCMD_I2C_SENDRECV` for register selection and readback, retaining the synthetic challenge, run limit, and 50 kHz fallback of V7b-1b. It still sends no certificate or signature over Bluetooth.

```sh
python3 tools/wcp-bt/test_bt7b1c.py
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-v7b1c-build --mode probe-v7b1c
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/new-private-v7b1c-build/probe-v7b1c
```

The host test emulates the bridge's rejection of the old one-byte `SEND` with `stop=1`, and checks that the new `SENDRECV` sequence succeeds. The [historical V7b-1c report](../docs/experiments/phase-c/v7b1c-offline-preparation.md) records the offline status. For a private inactive file set, select `--probe-mode probe-v7b1c` in `make_install.py` and supply a separately built `restore` artifact.

## Phase V7b-2: Bluetooth authentication responses

[`wcp-bt/wcp_bt_v7b2.c`](wcp-bt/wcp_bt_v7b2.c) extends V7b-1c to answer the phone's certificate request with `0xAA01` and a valid 20-byte challenge with `0xAA03`. The certificate and signature come from the unit's own coprocessor at runtime; no such bytes or private key are embedded in this repository. The public source keeps bounded chip jobs, link retries, and log minimization. A 908-byte certificate produces one 928-byte iAP2 packet split into two radio transfers.

```sh
python3 tools/wcp-bt/test_bt7b2.py
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-v7b2-build --mode probe-v7b2
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/new-private-v7b2-build/probe-v7b2
```

The host test uses a synthetic certificate and a signature derived from its synthetic challenge. It checks 160 cases, including exact packet decoding, two radio chunks, malformed challenges, retry and job limits, and error paths that send nothing. The [offline report](../docs/experiments/phase-c/v7b2-offline-preparation.md) distinguishes this reconstruction from the historical vehicle artifact. To prepare an inactive file set, select `--probe-mode probe-v7b2` and supply a separately built `restore` artifact.

## Phase V7c-1: offline Wi-Fi handoff prebuild

[`wcp-bt/wcp_bt_v7c1.c`](wcp-bt/wcp_bt_v7c1.c) adds a bounded Wi-Fi handoff sequence after Bluetooth MFi authentication. The SSID and passphrase come from the installed configuration at runtime; the public host test uses synthetic values. At this historical step the source was built and checked offline. It had not been staged on the vehicle.

```sh
python3 tools/wcp-bt/test_bt7c1.py
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-v7c1-build --mode probe-v7c1
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/new-private-v7c1-build/probe-v7c1
```

The synthetic host test passed 183 checks at the original prebuild. After the V7b-2a send-path correction and replay were added, it passes 196 checks. The [prebuild report](../docs/experiments/phase-c/v7c1-offline-prebuild.md) and [replay report](../docs/experiments/phase-c/v7c1-offline-replay.md) preserve that chronology. Keep any built executable outside the public repository.

## Phase V7b-2a: serialized radio transfers

[`wcp-bt/wcp_bt_v7b2a.c`](wcp-bt/wcp_bt_v7b2a.c) adds confirmation-gated `0x6200` transfers to the Bluetooth MFi authentication probe. The host fixture rejects a second transfer before the first is confirmed, reproducing the status-7 failure seen in the preceding vehicle run. Its certificate, challenge, Wi-Fi name, and passphrase are synthetic.

```sh
python3 tools/wcp-bt/test_bt7b2a.py
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-v7b2a-build --mode probe-v7b2a
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/new-private-v7b2a-build/probe-v7b2a
```

The host test passed 187 checks when V7b-2a was prepared. Its later V7c-1 replay extension brings the current suite to 196 checks. The [historical offline report](../docs/experiments/phase-c/v7b2a-offline-sequencing.md) records the earlier result. Any built executable must stay outside the public repository.

## Phase G: transient pairing counterparty

[`ap_pair.py`](ap_pair.py) implements the transient `POST /pair-setup` M1–M4 exchange and the encrypted control-channel frame decoder. It was prepared as a test-receiver component after the first `POST /pair-setup` observation. The [historical note](../docs/experiments/phase-g/g-pairing-counterparty.md) separates offline compatibility checks from later iPhone evidence.

```sh
python3 -m pip install cryptography srptools
python3 tools/test_ap_pair.py
```

The independent `srptools` client and local socket test pass 83 checks. `srptools` is required only for the test. This module does not publish an iPhone capture or connect to a head unit.

## Phase G: QNX preload build experiment

[`qnx-so/`](qnx-so/README.md) contains the generic clang/lld shared-library build from the 5 December feasibility work. It uses no proprietary QNX SDK files. Build output goes in the directory named by `OUT`; use an external directory when comparing against private firmware. The [historical analysis](../docs/experiments/phase-g/qnx-preload-feasibility.md) distinguishes ELF inspection from a runtime load test.

## Phase P0: receiver pairing crypto core

[`wcp-pair/`](wcp-pair/README.md) contains the host-tested transient pairing core and a QNX ARM build. The host suite uses synthetic inputs and passes 195 checks. Monocypher is vendored unchanged under its own license; the P0 code has no network or device access.

## Phase P1: Mac relay

[`ap_proxy.py`](ap_proxy.py) performs transient pairing on a Mac test receiver, forwards decrypted RTSP to the stock MIB receiver, encrypts responses, and relays SETUP-advertised TCP/UDP ports. [`carplay_ctrl_probe.py`](carplay_ctrl_probe.py) supplies the Bonjour receiver, invitation, and `--proxy` entry point used through P1. It saves raw captures to an owner-only directory outside the repository; review them before sharing. The [historical P1 plan](../docs/experiments/phase-p/p1-relay-offline-plan.md) distinguishes offline checks from the later vehicle result.

```sh
python3 tools/test_ap_proxy.py
python3 tools/carplay_ctrl_probe.py
```

The synthetic relay test passes 25 checks. The receiver probe needs macOS `dns-sd`, `cryptography`, and the local Wi-Fi/USB context described by each phase. Its read-only `car` mode additionally expects the pinned WirelessBridge checkout under `upstream/mib-std2-wirelessbridge/` and user-supplied `WCP_MIB_USER`/`WCP_MIB_PASSWORD` environment variables. No credentials or raw captures are stored in this repository. `--output DIR` selects a private output directory; the default is `~/WCP-private/`.

## Phase S1: QNX runtime patch experiment

[`qnx-so/rtpatch/`](qnx-so/rtpatch/qemu/README.md) contains a small ET_EXEC target, a preload library, and QEMU boot scripts that compare three ways of patching process text. The user supplies their own QNX 6.5 SDP and U-Boot image. No QNX files are included. The [historical result](../docs/experiments/phase-s/s1-qnx-runtime-patch.md) applies to the QEMU guest; it does not establish that the same method works on the vehicle.

## Phase S: SAL prototype and one-boot selector

[`wcp-sal/`](wcp-sal/README.md) contains the historical offline SAL library, host/QEMU fixtures, a one-boot selector, and an offline installation-file generator. The [build report](../docs/experiments/phase-s/s-offline-library-build.md) and [gate report](../docs/experiments/phase-s/s-install-gate-offline.md) separate source tests from vehicle evidence. The first A-hook address in this archived source was corrected after 5 December; this snapshot is not a vehicle-ready release.

## Later S/P research through 10 December

The [S0–S3 vehicle record](../docs/experiments/phase-s/s0-s3-vehicle-validation.md), [Part P B1–B5 build](../docs/experiments/phase-p/p-b1-b5-offline-build.md), [P2b media work](../docs/experiments/phase-p/p2b-media-path-offline.md), and [S4c/S4b vehicle results](../docs/research-timeline.md) document later revisions. The corrected Part S library, combined Part S/Part P library, updated Mac media relay, and vehicle-specific test runner from those stages are **not** contained in the public tool snapshot. The commands above exercise earlier source revisions and do not reproduce the 10 December vehicle result.

## Phase C0–C1: inactive start gate

`wcp-bt/install/run.sh` is the published gate used to select the original wireless adapter unless a one-time `armed` file names an available probe or restore copy. Its comments were translated into English from the historical gate; its selection logic is unchanged. The design adapts the [MIT-licensed upstream boot selector](https://github.com/kkrvch/mib-std2-wirelessbridge/tree/80e9e0cb7dd387e2fb97b7f142c7b941430209ff/native/boot), with the [upstream notice](../third_party/mib-std2-wirelessbridge-LICENSE) preserved.

`wcp-bt/make_install.py` prepares a private `cpu.conf.wcp`, the gate, and the selected probe/restore copies from a user-supplied original `cpu.conf` and locally built artifacts. It checks the original configuration hash, changes one service command line, checks both selected manifests, and writes owner-only files outside this repository. It does not connect to a head unit.

```sh
sh tools/wcp-bt/test_run_sh.sh
python3 tools/wcp-bt/make_install.py \
  --cpu-conf /path/to/your/original/cpu.conf \
  --build-output /path/to/private-b2-output \
  --output /path/to/private-phase-c-output
```

The host test runs the gate against dummy executables in a temporary directory. The private output includes proprietary patched binaries and stays outside the repository. The historical vehicle runner is not included here: it contains device-specific access assumptions and later-phase operations. The [C0–C1 report](../docs/experiments/phase-c/c0-c1-start-gate.md) separates the past vehicle observations from these offline reproduction tools.

## Phase C2b: SPP peer tools

The [C2b report](../docs/experiments/phase-c/c2b-peer-data-path.md) records a Mac RFCOMM pre-check and an Xperia M2 test. The public peer sources retain the historical SDP, connection, receive, and two-message send behavior; visible text was translated into English. They contain no paired-device address. Their raw runtime output can include addresses and payload bytes, so keep it in a private location and review it before sharing.

For macOS, `spp-peer/build.py` produces an ad hoc signed app in a fresh directory outside the repository. Launch the **app** through `open` so macOS can grant it Bluetooth permission. The historical Mac pre-check could list SDP services, but the Golf rejected its RFCOMM channel request before the data-path test.

```sh
BT_ADDRESS='YOUR_HEAD_UNIT_BLUETOOTH_ADDRESS'
python3 tools/spp-peer/build.py --output /path/to/private-mac-peer
open -W -n --stdout /path/to/private-mac-peer/peer.log \
  --stderr /path/to/private-mac-peer/peer.err \
  /path/to/private-mac-peer/SPPPeer.app --args sdp "$BT_ADDRESS"
```

For the Xperia test, `spp-android/build.py` builds an Android API 19 APK with Android build-tools 34.0.0 and generates a new **local test signing key** in the private output directory. It needs `javac`, `keytool`, and an Android SDK containing platform `android-19`. The historical peer was a Sony Xperia M2 on Android 4.4.4. The example uses its observed RFCOMM channel 5; check the target unit's SDP record first.

```sh
BT_ADDRESS='YOUR_HEAD_UNIT_BLUETOOTH_ADDRESS'
python3 tools/spp-android/build.py --output /path/to/private-android-peer
adb install -r /path/to/private-android-peer/wcp-spptest.apk
adb shell am start -S -n de.wcp.spptest/.Main -e mode sdp -e addr "$BT_ADDRESS"
adb shell am start -S -n de.wcp.spptest/.Main -e mode connect \
  -e addr "$BT_ADDRESS" -e channel 5 -e send none -e seconds 15
adb logcat -s WCPSPP
```

The historical active run used the same `connect` mode with the probe selected for one boot, a 60-second duration, and the app's fixed default message `WCP-AND-TEST\n` at 3 s and 10 s. The public build scripts make local tools only; they do not connect to a head unit or install an app on a phone. [Build checks](../evidence/phase-c/c2b-offline-verification.md) and the [redacted event extract](../evidence/phase-c/c2b-redacted.md) are separate from the historical vehicle result.

## Phase W1: offline WMM copy

`wcp-bt/wcp_wmm.c` reconstructs the historical P0254 AP-start hook. It sets `wmmEnabled` in message `0xA503` and logs the EDCA sets. The [W1 report](../docs/experiments/phase-w/w1-inactive-wmm-install.md) explains the historical AIFS validation error, which is intentionally preserved in this research variant. The [WMM profile](profiles/p0254t-wa-wmm.json) pins the final EDCA-copy hook and the `memcpy` import. The code adapts the already attributed MIB STD2 WirelessBridge linker and patcher; its original WMM logic follows this repository's license.

Build and verify in a fresh private directory with your own exact P0254 executable and the pinned upstream checkout:

```sh
python3 tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/private-wmm-build --mode wmm
python3 tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/private-wmm-build/wmm
```

`--mode all` includes WMM alongside the earlier probe and restore variants. To prepare an offline Phase C file set that also contains `wa.wmm`, pass `--include-wmm` to `make_install.py` with a build output containing the selected probe, restore, and WMM variants. The generated patched executable stays outside the repository. The public gate's `wmm` selection is covered by `test_run_sh.sh`; installing or arming it on a vehicle is a separate action.

## Phase D0–D1: bounded read probe

`wcp-bt/wcp_adf.c` reconstructs the five-read `adf0` probe described in the [D0–D1 report](../docs/experiments/phase-d/d0-d1-read-probe-preparation.md). It starts after AP-start response `0xa503`, sends at most five serial read requests, compares known Flash and RAM windows, and stops on a required mismatch. Its timeout check runs when another HIF message arrives. The source uses the attributed upstream HIF declarations and registration pattern; original additions follow this repository's license. The separate [P0254 read profile](profiles/p0254t-wa-adf0.json) pins the two hooks and the `ftime` import.

Supply your own exact P0254 wireless-adapter executable and UGZZF `X101A_D408` module image. The builder checks both hashes and places the generated `adf_expected.h`, which contains OEM bytes, exclusively in a fresh private output directory. The structural verifier needs the same image to compare all five generated windows independently:

```sh
python3 tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/private-adf-build --mode adf
python3 tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --artifact-dir /path/to/private-adf-build/adf
```

`--mode all` continues to build the earlier B2/C2/W variants; `adf` is selected explicitly because it needs the separate module image. The offline installation file-set tool accepts `--include-adf` when the selected probe, restore, and ADF artifacts are present in its build-output directory. The gate's `adf` selection is covered by the dummy-executable host test. Raw memory responses and build artifacts stay private.

## Phase E0: three-round L2 read probe

[`wcp-bt/wcp_adf2.c`](wcp-bt/wcp_adf2.c) extends the read-only `adf0` probe to 25 planned windows. It checks the cached dispatcher and its uncached alias first, compares the router table and `HipReq` handler with image-derived bytes, and samples 20 candidate RAM windows in three rounds. The public source contains no expected OEM bytes; `build.py` creates `adf2_expected.h` inside a fresh private output directory. Its two-hook profile is the same [P0254 read profile](profiles/p0254t-wa-adf0.json) used in D0.

```sh
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-e0-build --mode adf2
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --artifact-dir /path/to/new-private-e0-build/adf2
python3 tools/wcp-bt/test_adf2.py \
  --module-image /path/to/your/ugzzf_d408.bin \
  --artifact-dir /path/to/new-private-e0-build/adf2
```

The host test prints only pass/fail case names. The simulated module and probe exchange image-derived bytes internally, and the patched binary and generated header remain private. The offline file-set builder accepts `--include-adf2` when its build-output directory contains the selected probe and restore artifacts plus an `adf2` artifact. The one-boot gate recognizes `adf2`, then selects the stock executable on its next start. Building files and running the host test do not change a vehicle. See the [E0 preparation report](../docs/experiments/phase-e/e0-read-probe-preparation.md) for the read list and evidence boundary.

## Phase E1: bounded write-and-restore probe

[`wcp-bt/wcp_adfw.c`](wcp-bt/wcp_adfw.c) is the historical E1 logic reconstructed with English logs. It reads a fixed 256-byte candidate window, writes only its first aligned word through `0x3c126000`, verifies the entire window after each write, and restores the original word on the successful path. The only write command is `adf4`; `adf0` performs the reads. The build uses the same [P0254 read profile](profiles/p0254t-wa-adf0.json) and generates `adfw_expected.h` exclusively in a new private output directory.

```sh
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-e1-build --mode adfw
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --artifact-dir /path/to/new-private-e1-build/adfw
python3 tools/wcp-bt/test_adfw.py \
  --module-image /path/to/your/ugzzf_d408.bin \
  --artifact-dir /path/to/new-private-e1-build/adfw
```

The host test prints only case results; the full simulator output and patched executable stay private. The file-set builder accepts `--include-adfw` when its input contains the selected probe and restore artifacts plus an `adfw` artifact. The start gate recognizes `adfw` for one boot. Building and simulating these files do not change a vehicle. A failure during a live run could leave a test pattern in module RAM; E1 had not yet established whether restarting the MIB resets that RAM. The [E1 preparation report](../docs/experiments/phase-e/e1-write-probe-preparation.md) records the historical stage and its limits.

## Phase O8: read-only module-clock probe

[`wcp-bt/wcp_adft.c`](wcp-bt/wcp_adft.c) reads the module's cached RTOS `SYSTIM` block through `adf0`. It compares that clock with WA elapsed time after a controlled MIB restart. The exact module image supplies the initial dispatcher expectation only; `build.py` writes it to `adft_expected.h` in a fresh private output directory. The [P0254 read profile](profiles/p0254t-wa-adf0.json) supplies the same two host hooks used by E0 and E1.

```sh
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-o8-build --mode adft
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --artifact-dir /path/to/new-private-o8-build/adft
python3 tools/wcp-bt/test_adft.py \
  --module-image /path/to/your/ugzzf_d408.bin \
  --artifact-dir /path/to/new-private-o8-build/adft
```

The host test prints only case results. Its simulator data and patched executable stay private. The file-set builder accepts `--include-adft` when its input contains the selected probe and restore artifacts plus an `adft` artifact. The start gate selects `adft` for one boot and then returns to stock. The [O8 preparation report](../docs/experiments/phase-o/o8-module-clock-preparation.md) explains the clock interpretation and limits.

## Phase E2: pre-handler bytes in candidate module RAM

[`wcp-bt/ieh.py`](wcp-bt/ieh.py) generates the 672-byte SH-2A pre-handler with [`sh2a.py`](wcp-bt/sh2a.py). The IE includes a Bluetooth address and display strings, so supply them in a private JSON file **outside this repository**. The builder requires the 71-byte IE layout used in E2. For a syntax-only example, use the synthetic values from `test_ieh.py`: `bluetooth_address`, `name`, `manufacturer`, and `model` are the four JSON keys. Use the actual values only in a private build. Keep the JSON, generated header, code, patched executable, and raw logs private.

```sh
/path/to/python-with-capstone tools/wcp-bt/test_ieh.py
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --upstream /path/to/mib-std2-wirelessbridge \
  --ie-config /path/to/private-ie-config.json \
  --output /path/to/new-private-e2-build --mode adfc
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --ie-config /path/to/private-ie-config.json \
  --artifact-dir /path/to/new-private-e2-build/adfc
/path/to/python-with-capstone tools/wcp-bt/test_adfc.py \
  --module-image /path/to/your/ugzzf_d408.bin \
  --ie-config /path/to/private-ie-config.json \
  --artifact-dir /path/to/new-private-e2-build/adfc
```

`--mode adfc` uses the exact P0254 and UGZZF image checks from the preceding memory probes. It generates `adfc_expected.h` inside the private output directory and embeds the resulting bytes in the offline patched copy. The verifier regenerates the pre-handler from the same private JSON and checks the 15-step list, fixed write range, expected image windows, and hook changes. The host simulator checks 26 cases, including interrupted writes and changed memory. To prepare an offline file set with `wa.adfc`, supply a build-output directory containing the selected probe and restore variants plus `adfc`, and pass `--include-adfc` to `make_install.py`. The start gate recognizes `adfc` for one boot and then selects stock.

The [E2 preparation report](../docs/experiments/phase-e/e2-offline-preparation.md) and [vehicle result](../docs/experiments/phase-e/e2c-e2d-result.md) separate the historical private run from this public offline reconstruction. E2 stores code without routing a message to it, so it does not demonstrate a changed beacon.

## Phase E3: volatile AP-template entry and aggregate IE count

[`wcp-bt/wcp_adfe.c`](wcp-bt/wcp_adfe.c) extends E2 with one AP-start hook. It queues a fixed one-word router entry change only after the 672-byte pre-handler has been written and read back. The module image supplies the expected dispatcher and stock table bytes; the private IE JSON supplies the device-specific element. The separate [E3 profile](profiles/p0254t-wa-adfe.json) pins three hooks and the `ftime` and `memcpy` imports. The generated `adfe_expected.h`, patched executable, IE fields, and raw logs stay in a private directory outside the repository.

```sh
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --upstream /path/to/mib-std2-wirelessbridge \
  --ie-config /path/to/private-ie-config.json \
  --output /path/to/new-private-e3-build --mode adfe
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --module-image /path/to/your/ugzzf_d408.bin \
  --ie-config /path/to/private-ie-config.json \
  --artifact-dir /path/to/new-private-e3-build/adfe
/path/to/python-with-capstone tools/wcp-bt/test_adfe.py \
  --module-image /path/to/your/ugzzf_d408.bin \
  --ie-config /path/to/private-ie-config.json \
  --artifact-dir /path/to/new-private-e3-build/adfe
```

The structural verifier checks the fixed entry and restoration values, expected table and code bytes, three hook sites, and the six live-check times. The host simulator runs 32 checks. `make_install.py --include-adfe` accepts an offline build-output directory containing the selected probe and restore copies plus `adfe`; `run.sh` recognizes `adfe` for one boot. Building and simulating these files does not access a vehicle.

[`wlan_ie_counts.py`](wlan_ie_counts.py) reads a **private** radiotap pcap or pcapng capture and prints aggregate counts for one supplied BSSID. It prints no SSID, BSSID, payload, or filename. The BSSID argument stays in the local command line and must be obtained from a capture the user is authorized to inspect. The tool does not write output files. Its synthetic parser check is `python3 tools/test_wlan_ie_counts.py`.

```sh
python3 tools/wlan_ie_counts.py /path/to/private-monitor-capture.pcap \
  --bssid 02:11:22:33:44:55
```

The address above is synthetic. The historical iPhone watcher is not included: it contains device-specific access assumptions and private capture behavior. The [E3 outcome](../docs/experiments/phase-e/e3c-e3d-result.md) records its observed results separately from the published offline reconstruction.

## Phase V4: outgoing SPP probe

`probe-v4` requests outgoing SPP for the paired phone after the original WA connection call. It uses the [V4 profile](profiles/p0254t-wa-v4.json) and checks the hands-free peer, request count, spacing, and active SPP state. The original SPP UUID stays in place. The host simulator uses synthetic addresses and prints only case results.

```sh
python3 tools/wcp-bt/test_bt4.py
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-v4-build --mode probe-v4
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/new-private-v4-build/probe-v4
```

The host test requires clang. `make_install.py --probe-mode probe-v4` can prepare an offline file set when the build-output directory also contains a separately verified `restore` variant. These commands create private output files only; selection for a vehicle boot is a separate step. The [V4 preparation](../docs/experiments/phase-c/v4-offline-preparation.md) and [vehicle result](../docs/experiments/phase-c/v4-v2-result-and-return.md) distinguish the historical tested binary from this reconstruction.

## Phase V5: outgoing SPP substitution

`probe-v5` substitutes SPP for a selected message-profile connection request after hands-free is connected to the same phone. The original request is passed through whenever the bounded substitution conditions do not hold. The four-hook layout uses the same [P0254 V4 profile](profiles/p0254t-wa-v4.json); the V5 flag changes only the outgoing request logic. Host checks use synthetic addresses and a simulated HIF interface.

```sh
python3 tools/wcp-bt/test_bt5.py
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-v5-build --mode probe-v5
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/new-private-v5-build/probe-v5
```

The host test requires clang. `make_install.py --probe-mode probe-v5` prepares an offline file set when the build-output directory also contains a separately verified `restore` artifact. The tools do not connect to a vehicle. The [V5 preparation](../docs/experiments/phase-c/v5-offline-preparation.md) and [vehicle result](../docs/experiments/phase-c/v5-v2-vehicle-result.md) keep the reconstructed build and historical test evidence distinct.

## Phase V6: Bluetooth iAP2 link handshake

`probe-v6` retains V5's bounded outgoing SPP substitution and advances the Bluetooth iAP2 link through detection, SYN, SYN+ACK, and ACK. The receiver only queues the next step; transmission occurs after stock `ParseMessage` returns. It logs subsequent control traffic without answering identification requests. The same [P0254 four-hook profile](profiles/p0254t-wa-v4.json) applies.

```sh
python3 tools/wcp-bt/test_bt6.py
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/build.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --upstream /path/to/mib-std2-wirelessbridge \
  --output /path/to/new-private-v6-build --mode probe-v6
/path/to/python-with-pyelftools-and-capstone tools/wcp-bt/verify_patch.py \
  --binary /path/to/your/tsd.mibstd2.system.wirelessadapter.main \
  --artifact-dir /path/to/new-private-v6-build/probe-v6
```

The host test requires clang and uses only synthetic peers and packets. `make_install.py --probe-mode probe-v6` can prepare an offline file set when a separately verified `restore` artifact is present. Building and checking these files does not access a vehicle. See the [V6 preparation](../docs/experiments/phase-c/v6-offline-preparation.md) and [vehicle result](../docs/experiments/phase-c/v6-v2-vehicle-result.md) for the evidence boundary.

## Phase O1: offline module image inspection

[`re/ugzzf_sh.py`](re/ugzzf_sh.py) is the SH-2A inspection helper used during the historical UGZZF analysis. It accepts a **user-supplied raw image** loaded at `0x18010000`, uses Capstone 5 for disassembly, and prints results locally. Its `dis` and `refs` modes helped trace the AP frame path; `fsm`, `fsms`, and `hif` inspect CSR tables. It does not retrieve firmware or contact the vehicle.

```sh
python3 -m pip install 'capstone>=5,<6'
python3 tools/re/ugzzf_sh.py /path/to/private/ugzzf_d408.bin dis 0x182b50f8 0x182b5200
python3 tools/re/ugzzf_sh.py /path/to/private/ugzzf_d408.bin refs 0x183a342c
```

The helper was built for the `X101A_D408` image and has limited input validation. The historical one-off whole-image call graph was not published because it crashed sporadically in Capstone. Keep the supplied image, full disassembly, and any raw output private unless you have the right to redistribute them. The [O1 report](../docs/experiments/phase-o/o1-ap-template-path.md) contains the interpreted findings.

## iAP2 log analysis

## Public read-only capture tool

`mib_iap2_capture.py` retrieves `/dev/shmem/iap2_carplay.log` through FTP from a head unit you control. It prompts for the FTP password, creates a new local file with owner-only permissions, and leaves the head unit unchanged. The output file can contain device identifiers, Wi-Fi credentials, and authentication payloads; the tool requires a destination outside this repository.

```sh
python3 tools/mib_iap2_capture.py --host 192.0.2.1 --output ~/private-iap2.log
python3 tools/iap2_log_summary.py ~/private-iap2.log
```

Replace the example IP with your unit's address. The decoded log path was observed on the P0254 test unit with `mm-ipod` logging enabled. FTP carries credentials and data in cleartext, so use a trusted isolated connection. The capture tool was created after the historical vehicle experiments and was tested offline with a simulated FTP client.

## Public log summarizer

`iap2_log_summary.py` reads decoded iAP2 logs already copied to the local computer. It prints an allowlisted sequence of protocol events, transport fields, and Wi-Fi status codes. SSID and passphrase fields appear as `[REDACTED]`; certificate, challenge, response, and device UUID payloads stay in the local input file.

```sh
python3 tools/iap2_log_summary.py path/to/first-iap2.log path/to/second-iap2.log
```

The tool uses the Python standard library. It labels inputs as Session 1, Session 2, and so on, keeping local filenames out of its output. Review every excerpt before publishing it. The [Phase 2 report](../docs/experiments/p0480-iap2/phase-2.md) shows how the event sequence was interpreted.

## Historical test tools

The completed vehicle experiments used these private, device-specific runners:

| Experiment | Historical runner | Role |
| --- | --- | --- |
| Phase 0 | `mib_phase0.py` | Read-only inventory and capture of the original USB session |
| Phase 1 | `mib_phase1.py` | Driver backup, installation, verification, three USB checks, and rollback |
| Phase 2 | `mib_phase2.py` | Wi-Fi configuration, verification, USB session capture, hotspot observation, and rollback |
| Phase 2b | `mib_phase2b.py` | Bluetooth transport configuration, verification, USB session capture, and rollback to Phase 2 |

The runners used a separate MIT-licensed transport module from [mib-std2-wirelessbridge](https://github.com/kkrvch/mib-std2-wirelessbridge) and assumptions specific to the test vehicle. The Phase 1, 2, and 2b runners also depended on an OEM driver supplied privately for this unit. A public release of those runners requires credential handling, removal of device-specific values, and an independently reviewable rollback procedure.

The event summaries support comparison of the original USB identification, the newer driver's USB identification, the Wi-Fi configuration exchange, and the Bluetooth transport updates of Phase 2b.
