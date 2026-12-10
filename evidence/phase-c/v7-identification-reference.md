# V7 planning reference — redacted structural findings

This summarizes the private USB reference reviewed on 23 November 2026. It is not a raw `mm-ipod` log or a reusable identification packet. Device identifiers, addresses, WLAN secrets, certificates, challenges, and signatures are excluded.

| Evidence class | Finding | Use in the plan |
| --- | --- | --- |
| USB message order | `1D00`, `1D01`, `1D02`, `AA00`, `AA01`, `AA02`, `AA03`, `AA05` | Separate identification from MFi authentication |
| Early USB identification | 305-byte packet, without Bluetooth and Wi-Fi components | Baseline for field comparison |
| Phase 2b USB identification | 380-byte packet, including Bluetooth and Wi-Fi components | Identify candidate fields for a Bluetooth packet |
| USB active transport | USB component carried `TransportSupportsiAP2Connection` | Motivate a Bluetooth-component hypothesis for V7a |
| USB authentication implementation | MFi coprocessor reached through `mm-ipod` and I²C module | Define a separate V7b access investigation |

The table supports the design of a bounded test. iOS acceptance of the Bluetooth identification had not been measured at the time of this plan.
