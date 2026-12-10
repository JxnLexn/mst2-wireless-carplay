# Phase O8 T0–T1 — selected, redacted staging events

This is a bounded summary of the 20 November 2026 private record. It excludes IP and MAC addresses, credentials, raw FTP output, device identifiers, and build artifacts.

| Stage | Observed event |
| --- | --- |
| T0 | Original wireless adapter running from stock path; no armed selection |
| T1 attempt 1 | Upload stopped during asymmetric Mac-to-MIB packet loss; no `adft` copy installed |
| T1 attempt 2 | Upload stopped again; previous gate remained active; an unused empty temporary gate file remained |
| Network check | About 50% loss at 500-byte ping payload, 75% at 1,000 bytes, and complete loss from 1,200 bytes upward in the affected direction |
| Before attempt 3 | User corrected the connection problem; ping payloads up to 1,472 bytes completed without loss |
| T1 attempt 3 | `adft` copy and updated gate uploaded, hash and shell syntax checked, and staged atomically |
| End of T1 | No armed selection; unarmed gate chose stock; read-only clock probe remained inactive |

The cause of the earlier packet loss was not established. T1 supplied no module-clock result.
