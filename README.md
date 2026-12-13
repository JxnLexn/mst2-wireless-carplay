# MST2 Wireless CarPlay

> [!IMPORTANT]
> **Wireless CarPlay works in the Golf · vehicle status, 12 December 2026.** The MIB uses its built-in radio and receiver without a Mac or external adapter. Vehicle runs confirmed picture, controls, music, Siri, a call and the vehicle microphone. A first persistent S6u start selected both modified services and ran CarPlay; USB and wireless transitions worked in separate runs. **Working on:** automatic recovery after a longer Wi-Fi pause and the cause of occasional session ends. The failure-lockout and sleep/wake behavior of persistent operation still need vehicle checks.

Independent research into adding adapter-free Wireless CarPlay to the USB-only MIB2 Standard (MST2) head unit in a 2016 Volkswagen Golf 7 Variant. The approach reuses its built-in Wi-Fi module, which supports hotspot and client modes.

## Tested platform

- Vehicle: 2016 Volkswagen Golf 7 Variant.
- Head unit: MIB2 Standard, part number `3Q0035846`.
- Software: `MST2_EU_VW_ZR_P0254T`, MU version `0254`.
- Starting point: wired CarPlay works; the head unit has a built-in Wi-Fi hotspot.

Scope: the vehicle and software version listed above.

## Research status

**Published through 12 December 2026.** The integrated Wireless CarPlay prototype works on the tested MIB2 Standard unit; repeatability and long-term operation remain under study.

| Layer | Result by 12 December | Evidence |
| --- | --- | --- |
| Bluetooth and Wi-Fi handoff | The Golf completed Bluetooth iAP2 authentication; the iPhone joined its hotspot as a CarPlay network. | [V7b-2a](docs/experiments/phase-c/v7b2a-v2-v3-authentication.md) · [V7c-1](docs/experiments/phase-c/v7c1-v2-hotspot-and-pairing.md) |
| Audio format and translation | S4d–S4g isolated the wireless AAC requirement and brought music to the Golf through a Mac relay; pacing and WMM reduced glitches in short runs. | [H14](docs/experiments/phase-s/h14-audio-preparation.md) · [S4d–S4g](docs/experiments/phase-s/s4d-s4g-wireless-audio.md) |
| Receiver on the MIB | S5a moved pairing, encrypted control, picture and music onto the MIB; the Mac still announced and invited. | [S5a](docs/experiments/phase-s/s5a-direct-mib-receiver.md) |
| Autonomous wireless session | S6a moved announcement and invitation onto the MIB. Picture, music, Siri, a call and the vehicle microphone worked without a Mac. | [S6a](docs/experiments/phase-s/s6a-autonomous-mib-session.md) |
| USB transition | S6u demonstrated wireless-to-USB switching and a return to wireless in specific runs. A missed insertion and a missing repeat invitation remain open. | [S6u](docs/experiments/phase-s/s6u-usb-handoff.md) |
| Persistent start | The first checked persistent S6u start selected the wireless adapter and SAL library; both start watchers reported stable and the driver confirmed CarPlay. | [12 December start](docs/experiments/phase-s/dec12-persistent-vehicle-start.md) |
| Reconnection | A long Wi-Fi pause and an interrupted setup exposed missing automatic restarts. A diagnostic invitation restored the picture; bounded recovery logic passed offline QNX checks. | [Vehicle follow-up](docs/experiments/phase-s/dec12-connection-followup.md) · [Offline recovery](docs/experiments/phase-s/dec12-reconnection-offline.md) |

The [chronological record](docs/research-timeline.md) follows the Mac-mediated tests, MIB integration and 12 December follow-ups. Full raw device captures and original firmware remain outside this public repository.

## How the prototype works

These diagrams show the S6a/S6u vehicle prototype tested on 11–12 December 2026. S6a used a brief USB CarPlay prelude; S6u also started wirelessly after a boot without a cable. The wireless sessions ran on the MIB without a Mac.

### From iPhone to the MIB display

```mermaid
flowchart TB
    phone["iPhone"]

    subgraph mib["Golf MIB2 Standard"]
        direction TB
        radio["Wireless adapter + built-in UGZZF radio<br/>Bluetooth iAP2, Wi-Fi hotspot"]
        discovery["wcp_sp.so<br/>Bonjour announcement + iPhone invitation"]
        session["wcp_sp.so<br/>Pairing, control channel, media translation"]
        receiver["Existing CarPlay / AirPlay plug-in"]
        display["HMI + display + vehicle controls"]
        sound["Vehicle speakers and microphone"]
    end

    phone <-->|"Bluetooth iAP2 handoff + Golf Wi-Fi hotspot"| radio
    discovery <-->|"Bonjour and CarPlay Control API"| phone
    phone <-->|"Wireless CarPlay session"| session
    session <--> receiver
    receiver <--> display
    receiver <--> sound

    classDef phone fill:#e8f2ff,stroke:#4a82bb,color:#1f2937
    classDef mib fill:#ecf7ee,stroke:#4b9b68,color:#1f2937
    class phone phone
    class radio,discovery,session,receiver,display,sound mib
```

### Inside the MIB software

```mermaid
flowchart TB
    boot["Start gates<br/>cpu.conf + run.sh<br/>one-boot or persistent"]
    wa["wirelessadapter.main<br/>Bluetooth iAP2 + radio setup"]
    sal["sal.main<br/>LD_PRELOAD loads wcp_sp.so"]

    subgraph library["wcp_sp.so inside sal.main"]
        direction TB
        ti["wcp_t / wcp_i<br/>Bonjour + invitation"]
        pr["wcp_p / wcp_r<br/>Pairing, encrypted control,<br/>request translation"]
        ma["wcp_m<br/>Video + event streams"]
        audio["wcp_ab / wcp_a / wcp_aac<br/>AAC ↔ PCM + vehicle microphone"]
        hooks["Part S · hooks R / G / A / F<br/>HMI start, session creation,<br/>completion and failure"]
        usb["Part S · hooks U / V<br/>USB insertion and removal"]
        ti --> pr
        pr --> ma
        pr --> audio
        pr --> hooks
        usb --> hooks
    end

    plugin["Existing CarPlay / AirPlay plug-in"]
    hmi["HMI, display and vehicle I/O"]

    boot --> wa
    boot --> sal
    wa <-->|"Bluetooth + Wi-Fi"| iphone["iPhone"]
    iphone <-->|"USB CarPlay when attached"| sal
    iphone <-->|"Bonjour / invitation"| ti
    iphone <-->|"Control + media over Wi-Fi"| pr
    sal --> library
    pr --> plugin
    ma <--> plugin
    audio <--> plugin
    hooks <-->|"state + configuration"| hmi
    plugin <--> hmi

    classDef stock fill:#e8f2ff,stroke:#4a82bb,color:#1f2937
    classDef extension fill:#ecf7ee,stroke:#4b9b68,color:#1f2937
    classDef start fill:#fff4db,stroke:#bd8530,color:#1f2937
    class wa,sal,plugin,hmi stock
    class ti,pr,ma,audio,hooks,usb extension
    class boot start
```

The library is preloaded into the existing SAL process. Its socket and DNS-SD wrappers handle discovery, pairing and stream translation; hooks R/G/A/F connect wireless session state to the existing SAL and HMI path. S6u added hooks U/V for USB insertion and removal. The first persistent start worked on the vehicle; its failure lockout and sleep/wake behavior remain to be tested there.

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

    subgraph implementation["6 Dec · Hooks and pairing"]
        direction LR
        s03["S0–S3<br/>SAL checks"] --> pb["P B1–B5<br/>pairing"]
    end

    subgraph media["9 Dec · Media path"]
        direction LR
        f2["F2/E5<br/>media gap"] --> p2b["P2b<br/>translation"]
    end

    subgraph display["10 Dec · Vehicle results"]
        direction LR
        s3b["U1/S3b<br/>hooks"] --> s4["S4<br/>screen setup"] --> s4c["S4c<br/>Mac relay"] --> s4b["S4b<br/>Wi-Fi image"]
    end

    subgraph audio_detour["↳ Wireless audio gap"]
        direction LR
        h14["H14<br/>diagnosis"] --> s4de["S4d/e<br/>offline plans"]
    end

    subgraph audio11["11 Dec · Wireless audio"]
        direction LR
        s4de_run["S4d/e<br/>formats"] --> s4f["S4f<br/>first sound"] --> s4g["S4g<br/>WMM + pacing"]
    end

    subgraph mib11["11 Dec · MIB receiver"]
        direction LR
        s5a["S5a<br/>direct pairing"] -.-> mdnsfix["↳ mDNS<br/>interface fix"] --> s6a["S6a<br/>no Mac"]
    end

    subgraph usb11["11 Dec · USB transition"]
        s6u["S6u<br/>USB handoff"]
    end

    subgraph operation11["11 Dec · Future operation"]
        dplan["D0–D5<br/>offline plan"]
    end

    subgraph safety12["12 Dec · Start safety"]
        guard12["offline<br/>gate checks"]
    end

    subgraph vehicle12["12 Dec · Vehicle follow-up"]
        direction LR
        durable12["persistent<br/>S6u start"] --> switch12["USB ↔ Wi-Fi"] -.-> gap12["↳ reconnect<br/>gap"]
    end

    subgraph recovery12["12 Dec · Recovery study"]
        retry12["bounded retry<br/>offline"]
    end

    radio -.-> radio_detour --> bt -.-> auth_detour --> handoff --> receiver -.-> sal_detour --> implementation --> media --> display -.-> audio_detour --> audio11 --> mib11 --> usb11 --> operation11 --> safety12 --> vehicle12 --> recovery12

    classDef path fill:#e8f2ff,stroke:#4a82bb,color:#1f2937
    classDef detour fill:#fff4db,stroke:#bd8530,color:#1f2937
    class p0480,a1,b1,b2,c,v4,v5,v6,v7a,v7b2,v7c,g,p0,f3,p1,s03,pb,f2,p2b,s3b,s4,s4c,s4b path
    class w,d,o,e,v7b1,v7b1b,v7b1c,h1b,f9,s,h14,s4de detour
    class s4de_run,s4f,s4g,s5a,s6a,s6u path
    class mdnsfix,dplan,guard12,gap12,retry12 detour
    class durable12,switch12 path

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
    click s03 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s0-s3-vehicle-validation.md"
    click pb href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-p/p-b1-b5-offline-build.md"
    click f2 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-p/p2b-media-path-offline.md"
    click p2b href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-p/p2b-media-path-offline.md"
    click s3b href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s3b-vehicle-validation.md"
    click s4 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s4-mac-relay-first-session.md"
    click s4c href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s4c-vehicle-session.md"
    click s4b href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s4b-wireless-picture.md"
    click h14 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/h14-audio-preparation.md"
    click s4de href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/h14-audio-preparation.md"
    click s4de_run href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s4d-s4g-wireless-audio.md"
    click s4f href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s4d-s4g-wireless-audio.md"
    click s4g href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s4d-s4g-wireless-audio.md"
    click s5a href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s5a-direct-mib-receiver.md"
    click mdnsfix href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s5a-direct-mib-receiver.md"
    click s6a href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s6a-autonomous-mib-session.md"
    click s6u href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/s6u-usb-handoff.md"
    click dplan href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/d0-d5-persistent-operation-offline.md"
    click guard12 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/dec12-recovery-and-diagnostics.md"
    click durable12 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/dec12-persistent-vehicle-start.md"
    click switch12 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/dec12-connection-followup.md"
    click gap12 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/dec12-connection-followup.md"
    click retry12 href "https://github.com/JxnLexn/mst2-wireless-carplay/blob/main/docs/experiments/phase-s/dec12-reconnection-offline.md"
```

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

<details>
<summary><strong>S0–S3 · P B1–B5 — first vehicle hooks and pairing build</strong> (6 December)</summary>

S0–S2 confirmed the SAL baseline, inactive selector, and library load on the vehicle. S3 exposed a normal-teardown hook error that offline tracing corrected. Part P built pairing, Wi-Fi-only Bonjour advertising, and invitation offline; S5/S6 remained staged future work.

- [S0–S3 vehicle record](docs/experiments/phase-s/s0-s3-vehicle-validation.md) and [selected redacted events](evidence/phase-s/s0-s3-redacted.md)
- [Part P B1–B5 offline build](docs/experiments/phase-p/p-b1-b5-offline-build.md) and [S5/S6 preparation](docs/experiments/phase-s/s5-s6-offline-preparation.md)

</details>

<details>
<summary><strong>F2/E5 · P2b — prepare paired media</strong> (9 December)</summary>

Receiver analysis identified the screen cipher mismatch. The Mac relay and a future MIB library gained separate media-translation paths; host and QNX guest checks passed. Offline analysis also clarified the selector's recovery path.

- [Media path and QNX checks](docs/experiments/phase-p/p2b-media-path-offline.md)
- [Recovery analysis](docs/experiments/phase-s/recovery-path-analysis.md)

</details>

<details>
<summary><strong>U1 · S3b · S4 · S4c · S4b · H14 — vehicle image and audio gap</strong> (10 December)</summary>

S3b confirmed the corrected hooks. S4 reached a wireless receiver session; S4c kept picture, controls, music, and Siri on the MIB with a Mac and USB-connected iPhone. S4b moved the iPhone onto the Golf Wi-Fi and kept picture and controls, while audio format negotiation prevented a sound stream. S4d/e and a conditional AAC path were prepared offline.

- [U1/S3b](docs/experiments/phase-s/s3b-vehicle-validation.md), [S4](docs/experiments/phase-s/s4-mac-relay-first-session.md), [S4c](docs/experiments/phase-s/s4c-vehicle-session.md), and [S4b](docs/experiments/phase-s/s4b-wireless-picture.md)
- [H14 audio preparation](docs/experiments/phase-s/h14-audio-preparation.md) and [selected redacted events](evidence/phase-s/s3b-s4b-redacted.md)

</details>

<details>
<summary><strong>S4d–S4g · S5a · S6a · S6u — sound, integration and USB transition</strong> (11 December)</summary>

S4d–S4g found the wireless AAC requirement and brought music over the Mac relay. S5a moved pairing and media processing into the MIB. S6a moved announcement and invitation there too, then confirmed the vehicle microphone. S6u tested USB insertion/removal hooks and both transition directions, while exposing repeatability gaps.

- [S4d–S4g audio](docs/experiments/phase-s/s4d-s4g-wireless-audio.md) and [S5a direct MIB receiver](docs/experiments/phase-s/s5a-direct-mib-receiver.md)
- [S6a autonomous session](docs/experiments/phase-s/s6a-autonomous-mib-session.md) and [S6u USB handoff](docs/experiments/phase-s/s6u-usb-handoff.md)
- [D0–D5 persistent-operation plan](docs/experiments/phase-s/d0-d5-persistent-operation-offline.md) (offline only)
- [Selected redacted events](evidence/phase-s/s4d-s6u-redacted.md)

</details>

<details>
<summary><strong>12 December — persistent start, handoff and recovery study</strong></summary>

The first checked persistent S6u start ran Wireless CarPlay in the Golf. Further vehicle runs switched between USB and Wi-Fi, while a longer Wi-Fi pause exposed a missing automatic re-invitation. Start-gate failure cases, bounded retry and live diagnostic limits were investigated separately offline.

- [Persistent vehicle start](docs/experiments/phase-s/dec12-persistent-vehicle-start.md) and [USB/reconnection observations](docs/experiments/phase-s/dec12-connection-followup.md)
- [Offline retry study](docs/experiments/phase-s/dec12-reconnection-offline.md) and [start-gate/diagnostic safety](docs/experiments/phase-s/dec12-recovery-and-diagnostics.md)
- [Selected redacted events](evidence/phase-s/dec12-redacted.md)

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
