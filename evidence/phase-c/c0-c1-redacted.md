# Phase C0–C1 — selected result

This summary comes from the private C0/C1 vehicle records and the contemporaneous test plan of 19 November 2026. Device addresses, access details, full service output, and proprietary files remain private. User-confirmed functional checks are identified separately from file and process checks.

| Stage | Selected observation | Basis |
| --- | --- | --- |
| C0 | Original `cpu.conf` and wireless adapter hashes matched | Read-only file checks |
| C0 | `/bin/sh` present; root writable; approximately 3.3 GB free on `/tsd/var` | Read-only system checks |
| C0 | `cpu.conf` mode `777`; QNX `df` output had no header | File listing and parser correction |
| C1 | Uploaded gate, two copies, and backup were read back and hash-checked | Historical runner checks |
| C1 | `cpu.conf.wcp`: 26,568 bytes; SHA-256 `77418008c981b3f9ce6d392cf138002a88e60682a85e00e0b8cac22cfdd814bb` | Readback after the one-line change |
| C1 | Gate dry run selected the original wireless adapter | On-device dry-run output |
| C1 | After restart, the original wireless adapter path ran; `armed` and `started` were absent | Process and file checks |
| C1 | Wi-Fi and Telnet worked | On-device checks |
| C1 | Bluetooth hands-free and wired CarPlay worked normally | User-confirmed checks |

The public offline generator reproduced the same `cpu.conf.wcp` hash from the recorded original file. The public gate and rebuilt B2 copies are source-level reproductions and have their own hashes.
