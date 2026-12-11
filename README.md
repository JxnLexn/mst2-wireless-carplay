# MST2 Wireless CarPlay

> [!IMPORTANT]
> **Latest vehicle result · 10 December 2026:** The iPhone connected over the Golf's Wi-Fi, and CarPlay video and controls appeared on the MIB display. A Mac still handled the invitation, pairing, and video relay. **Working on:** wireless audio compatibility and moving the relay into the MIB. Detailed public reports currently cover work through 5 December.

Independent research into adding adapter-free Wireless CarPlay to the USB-only MIB2 Standard (MST2) head unit in a 2016 Volkswagen Golf 7 Variant. The approach reuses its built-in Wi-Fi module, which supports hotspot and client modes.

## Tested platform

- Vehicle: 2016 Volkswagen Golf 7 Variant.
- Head unit: MIB2 Standard, part number `3Q0035846`.
- Software: `MST2_EU_VW_ZR_P0254T`, MU version `0254`.
- Starting point: wired CarPlay works; the head unit has a built-in Wi-Fi hotspot.

Scope: the vehicle and software version listed above.

## Research status

**Published through 5 December 2026.** The goal is an integrated Wireless CarPlay session on the tested MIB2 Standard unit.

| Layer | Result at this cutoff | Evidence |
| --- | --- | --- |
| Bluetooth and Wi-Fi handoff | The Golf completed Bluetooth iAP2 authentication; the iPhone joined its hotspot as a CarPlay network. | [V7b-2a](docs/experiments/phase-c/v7b2a-v2-v3-authentication.md) · [V7c-1](docs/experiments/phase-c/v7c1-v2-hotspot-and-pairing.md) |
| Receiver pairing | Transient pairing and the encrypted control channel worked with a Mac test receiver on the Golf hotspot. | [G2c](docs/experiments/phase-g/g2c-transient-pairing.md) |
| Existing MIB receiver | Behind the Mac relay, the stock receiver processed AirPlay control through `RECORD`. A later wireless `SETUP` exposed missing USB-only SAL initialization and restarted the unit. | [P1 H1](docs/experiments/phase-p/p1-h0-h1-relay-result.md) · [H1b diagnosis](docs/experiments/phase-p/p1-h1b-crash-cause.md) |
| SAL integration | A guarded library and one-boot selector were built and checked offline. Vehicle validation of this path was still pending. | [Phase S build](docs/experiments/phase-s/s-offline-library-build.md) · [selector](docs/experiments/phase-s/s-install-gate-offline.md) |

A complete Wireless CarPlay session on the MIB had not been demonstrated by this cutoff.

## Safety

This project documents experimental work on one 2016 Golf 7 Variant with MIB2 Standard P0254T. Changes to infotainment software may interrupt CarPlay or other head-unit functions. Verify the exact hardware and software version, keep tested backups and a recovery path, and perform experiments with the vehicle parked. Work on equipment you own or are authorized to service. The [LICENSE](LICENSE) contains the warranty and liability terms.

## Phase map

```mermaid
flowchart TB
    subgraph radio["19–21 Nov · Radio and Bluetooth"]
        direction LR
        p0480["P0480<br/>iAP2"] --> a1["A1<br/>Wi-Fi"] --> b1["B1<br/>profile"] --> b2["B2<br/>BT probe"] --> c["C2b<br/>SPP"]
    end

    subgraph radio_detour["↳ iPhone silent on SPP"]
        direction LR
        w["W<br/>WMM"] --> d["D<br/>module"] --> o["O<br/>beacon"] --> e["E3<br/>Apple IE"]
    end

    subgraph bt["21–23 Nov · iAP2 over Bluetooth"]
        direction LR
        v4["V4<br/>SPP path"] --> v5["V5<br/>iPhone reply"] --> v6["V6<br/>iAP2 link"] --> v7a["V7a<br/>identify"]
    end

    subgraph auth_detour["↳ MFi read error"]
        direction LR
        v7b1["V7b-1<br/>diagnose"] --> v7b1b["V7b-1b<br/>compare"] --> v7b1c["V7b-1c<br/>repair"]
    end

    subgraph handoff["5 Dec · Wi-Fi handoff"]
        direction LR
        v7b2["V7b-2a<br/>MFi auth"] --> v7c["V7c-1<br/>Golf Wi-Fi"] --> g["G2c<br/>pairing"]
    end

    subgraph receiver["5 Dec · Receiver"]
        direction LR
        p0["P0<br/>crypto"] --> f3["F3<br/>USB control"] --> p1["P1<br/>MIB relay"] --> h1b["H1b<br/>SAL crash"]
    end

    subgraph sal_detour["↳ USB-only SAL setup"]
        direction LR
        f9["F9<br/>trace"] --> s["S<br/>integration"]
    end

    subgraph display["10 Dec · Display result"]
        direction LR
        s4c["S4c<br/>Mac relay"] --> s4b["S4b<br/>Wi-Fi image"] --> h14["H14<br/>audio"]
    end

    radio -.-> radio_detour --> bt -.-> auth_detour --> handoff --> receiver -.-> sal_detour --> display

    classDef path fill:#e8f2ff,stroke:#4a82bb,color:#1f2937
    classDef detour fill:#fff4db,stroke:#bd8530,color:#1f2937
    class p0480,a1,b1,b2,c,v4,v5,v6,v7a,v7b2,v7c,g,p0,f3,p1,s4c,s4b path
    class w,d,o,e,v7b1,v7b1b,v7b1c,h1b,f9,s,h14 detour

    click p0480 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/p0480-iap2/phase-2b.md"
    click a1 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-a/a1-wifi-pairing-gate.md"
    click b1 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-b/b1-wireless-adapter-profile.md"
    click b2 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-b/b2-bluetooth-prototype.md"
    click c href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-c/c2b-peer-data-path.md"
    click w href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-w/w2-w4-wmm-capture.md"
    click d href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-d/d2-d3-read-result.md"
    click o href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-o/o1-ap-template-path.md"
    click e href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-e/e3c-e3d-result.md"
    click v4 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-c/v4-v2-result-and-return.md"
    click v5 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-c/v5-v2-vehicle-result.md"
    click v6 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-c/v6-v2-vehicle-result.md"
    click v7a href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-c/v7a-v2-identification-result.md"
    click v7b1 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-c/v7b1-v2-device-result.md"
    click v7b1b href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-c/v7b1b-v2b-usb-control.md"
    click v7b1c href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-c/v7b1c-offline-preparation.md"
    click v7b2 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-c/v7b2a-v2-v3-authentication.md"
    click v7c href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-c/v7c1-v2-hotspot-and-pairing.md"
    click g href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-g/g2c-transient-pairing.md"
    click p0 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-p/p0-crypto-core.md"
    click f3 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-f/f3-usb-pairing-bits.md"
    click p1 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-p/p1-h0-h1-relay-result.md"
    click h1b href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-p/p1-h1b-crash-cause.md"
    click f9 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/f9-sal-usb-initialization.md"
    click s href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s-offline-library-build.md"
    click s4c href "https://github.com/JxnLexn/mst2-wireless-carplay#s4c"
    click s4b href "https://github.com/JxnLexn/mst2-wireless-carplay#s4b"
    click h14 href "https://github.com/JxnLexn/mst2-wireless-carplay#h14"
```

### S4c

On 10 December, a Mac-mediated session showed a sustained CarPlay image, controls, music, and Siri on the MIB.

### S4b

The iPhone connected over the Golf's Wi-Fi. The MIB displayed CarPlay video and responded to controls while the Mac relayed the invitation, pairing, and video. Wireless audio remains under investigation.

### H14

The next experiment examines wireless audio negotiation. Detailed public reports for these vehicle results are pending; the [full research record](docs/research-timeline.md) currently covers work through 5 December.

<details>
<summary><strong>P0480 · A · B — establish the starting point</strong> (19 November)</summary>

The P0480 driver study mapped iAP2 transport announcements. A1 tested a Wi-Fi-only invitation; B mapped the P0254 wireless adapter and prepared the first Bluetooth probe.

- [Vehicle baseline](docs/baseline.md) and [P0480 Phase 2b](docs/experiments/p0480-iap2/phase-2b.md)
- [A1 Wi-Fi pairing gate](docs/experiments/phase-a/a1-wifi-pairing-gate.md)
- [B1 adapter profile](docs/experiments/phase-b/b1-wireless-adapter-profile.md) and [B2 probe](docs/experiments/phase-b/b2-bluetooth-prototype.md)

</details>

<details>
<summary><strong>C · W · D · O · E — establish the radio path</strong> (19–21 November)</summary>

C tested Bluetooth SPP on the vehicle. W measured WMM behavior. D and O investigated the radio-module firmware and volatile RAM access; E put an Apple information element into transmitted hotspot frames for one boot.

- [C2b SPP data path](docs/experiments/phase-c/c2b-peer-data-path.md) and [W2–W4 WMM capture](docs/experiments/phase-w/w2-w4-wmm-capture.md)
- [D2–D3 module reads](docs/experiments/phase-d/d2-d3-read-result.md) and [O1 AP template path](docs/experiments/phase-o/o1-ap-template-path.md)
- [E1 RAM write check](docs/experiments/phase-e/e1-vehicle-result.md) and [E3 Apple IE on air](docs/experiments/phase-e/e3c-e3d-result.md)

</details>

<details>
<summary><strong>V4–V7 — authenticate and hand off to Wi-Fi</strong> (21 November–5 December)</summary>

These revisions established an outgoing Bluetooth connection, an iAP2 link, accepted identification, MFi authentication, and autonomous iPhone association with the Golf hotspot.

- [V5 iPhone response](docs/experiments/phase-c/v5-v2-vehicle-result.md), [V6 iAP2 link](docs/experiments/phase-c/v6-v2-vehicle-result.md), and [V7a identification](docs/experiments/phase-c/v7a-v2-identification-result.md)
- [V7b-2a authentication](docs/experiments/phase-c/v7b2a-v2-v3-authentication.md)
- [V7c-1 hotspot join](docs/experiments/phase-c/v7c1-v2-hotspot-and-pairing.md) and [iOS receiver diagnosis](docs/experiments/phase-c/v7c1-ios-sysdiagnose.md)

</details>

<details>
<summary><strong>G · P · F — test pairing and the receiver</strong> (5 December)</summary>

G confirmed transient pairing with a Mac receiver over the Golf hotspot. P built a pairing core; P1 then used an iPhone-to-Mac USB link and the Golf hotspot to relay control traffic to the stock MIB receiver. F3 clarified iOS pairing selection, and H1b located a crash in SAL's USB-dependent setup.

- [G2c pairing result](docs/experiments/phase-g/g2c-transient-pairing.md) and [G2b control limitation](docs/experiments/phase-g/g2b-g2c-ios-sysdiagnose.md)
- [P0 crypto core](docs/experiments/phase-p/p0-crypto-core.md), [F3 USB pairing behavior](docs/experiments/phase-f/f3-usb-pairing-bits.md), and [P1 relay result](docs/experiments/phase-p/p1-h0-h1-relay-result.md)
- [H1b crash cause](docs/experiments/phase-p/p1-h1b-crash-cause.md)

</details>

<details>
<summary><strong>F9 · S — prepare the SAL session path</strong> (5 December)</summary>

Offline analysis traced the HMI start, iAP2 service, and teardown paths. The first SAL library and one-boot selector were then built and tested locally and in QEMU. The [first source snapshot](docs/experiments/phase-s/s-offline-library-build.md) retains a teardown-hook address corrected after this cutoff and is an archival prototype.

- [F9 USB initialization dependency](docs/experiments/phase-s/f9-sal-usb-initialization.md) and [S0–S7 plan](docs/experiments/phase-s/s0-s7-library-plan.md)
- [QEMU runtime patch](docs/experiments/phase-s/s1-qnx-runtime-patch.md), [HMI start trigger](docs/experiments/phase-s/s1-hmi-start-trigger.md), and [teardown analysis](docs/experiments/phase-s/s1-wireless-teardown.md)
- [SAL library build](docs/experiments/phase-s/s-offline-library-build.md) and [one-boot selector](docs/experiments/phase-s/s-install-gate-offline.md)

</details>

[Full chronological research record](docs/research-timeline.md) · [Tools and reproduction notes](tools/README.md) · [Redacted evidence](evidence/)

## Prior work and acknowledgements

- [MIB STD2 Toolbox](https://github.com/olli991/mib-std2-pq-zr-toolbox) by Olli and contributors was used as a research and diagnostic tool. Its code and MIT license remain with the upstream project.
- [mib-std2-wirelessbridge](https://github.com/kkrvch/mib-std2-wirelessbridge) by its contributors provided a read-only collector and technical starting points for private prototypes. The published B1 profile, B2 Bluetooth source, and C start gate adapt parts of that project; the [upstream MIT notice](third_party/mib-std2-wirelessbridge-LICENSE) accompanies them. Other private prototype code is also derived from that project. Future publications of derived code will preserve the upstream copyright notices and MIT license rights.
- [Monocypher](https://monocypher.org/) was used in a private cryptographic prototype under its own BSD-2-Clause/CC0 terms.

Research, prototype code, and documentation were developed with assistance from **Claude Opus 5.5** and **GPT-6 Sol**. Experimental results are identified separately from hypotheses and untested implementations.

## License and independence

Original material in this repository is offered under the [PolyForm Noncommercial License 1.0.0](LICENSE). Noncommercial use, modification, and sharing are permitted under its terms. Commercial use requires separate permission from the copyright holder. Third-party components and Volkswagen, Apple, and QNX software retain their respective rights and licenses.

This independent project is maintained by Jan Leon. Product names identify the systems under study.
