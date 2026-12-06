# Research tools

## Phase B1: offline wireless adapter profile check

`profiles/p0254t-wa.json` records the B1 mapping of the P0254 wireless adapter executable. `verify_wa_profile.py` checks a user-supplied copy of that exact executable: SHA-256, ELF/ARM layout, function starts in `.ARM.exidx`, and the seven recorded `BL` hook targets. It reads the file without changing it and needs only Python's standard library.

```sh
python3 tools/verify_wa_profile.py \
  tools/profiles/p0254t-wa.json \
  /path/to/your/tsd.mibstd2.system.wirelessadapter.main
```

The binary and any device logs stay outside this repository. A different firmware hash is rejected before address checks. The [B1 report](../docs/experiments/phase-b/b1-wireless-adapter-profile.md) explains the mapping and its limits. The profile adapts the structure and selected hook mappings of the [MIT-licensed upstream P0480 profile](https://github.com/kkrvch/mib-std2-wirelessbridge/blob/80e9e0cb7dd387e2fb97b7f142c7b941430209ff/profiles/p0480t-cpu.json); its [copyright and permission notice](../third_party/mib-std2-wirelessbridge-LICENSE) is included here. Original P0254 findings are covered by this repository's license.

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
