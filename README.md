# MST2 Wireless CarPlay

Independent research into adding adapter-free Wireless CarPlay to the USB-only MIB2 Standard (MST2) head unit in a 2016 Volkswagen Golf 7 Variant. The approach reuses its built-in Wi-Fi module, which supports hotspot and client modes.

## Tested platform

- Vehicle: 2016 Volkswagen Golf 7 Variant.
- Head unit: MIB2 Standard, part number `3Q0035846`.
- Software: `MST2_EU_VW_ZR_P0254T`, MU version `0254`.
- Starting point: wired CarPlay works; the head unit has a built-in Wi-Fi hotspot.

Findings from this vehicle and software version must not be assumed to apply to other MIB2 variants.

The [research baseline](docs/baseline.md) records the starting state observed on 19 November 2026. Later experiments will be documented under their original phase and test identifiers.

## Status

This is ongoing interoperability research. An end-to-end Wireless CarPlay session on the head unit has **not** yet been demonstrated. This public repository currently contains no implementation, installation package, OEM firmware, patched binaries, credentials, or raw device logs.

## Prior work and acknowledgements

- [MIB STD2 Toolbox](https://github.com/olli991/mib-std2-pq-zr-toolbox) by Olli and contributors was used as a research and diagnostic tool. The Toolbox is MIT-licensed; no Toolbox code is included here.
- [mib-std2-wirelessbridge](https://github.com/kkrvch/mib-std2-wirelessbridge) by its contributors provided a read-only collector and technical starting points for private prototypes. Some private prototype code is derived from that MIT-licensed project. No WirelessBridge code is included in this initial public repository. Any future publication of derived code must retain its original notices and license rights.
- [Monocypher](https://monocypher.org/) was used in a private cryptographic prototype under its own BSD-2-Clause/CC0 terms. It is not included here.

Research, prototype code, and documentation were developed with assistance from **Claude Opus 5.5** and **GPT-6 Sol**. Experimental results are identified separately from hypotheses and untested implementations.

## License and independence

Original material in this repository is offered under the [PolyForm Noncommercial License 1.0.0](LICENSE). Noncommercial use, modification, and sharing are permitted under its terms. Commercial use requires separate permission from the copyright holder. Third-party components retain their own licenses; this license does not cover Volkswagen, Apple, or QNX software.

This is an independent project. It is not affiliated with or endorsed by Volkswagen, Apple, BlackBerry/QNX, or the authors of the projects acknowledged above. Product names are used only to identify the systems under study.
