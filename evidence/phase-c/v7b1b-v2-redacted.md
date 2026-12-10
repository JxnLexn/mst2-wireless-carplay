# V7b-1b redacted same-boot comparison

This table paraphrases private vehicle logs from 23 November 2026. It includes the outcome and bounds of each transaction, with certificate contents, signatures, device identifiers, and payloads removed.

| Stage | Device state and operation | Observation |
| --- | --- | --- |
| V2a preflight | USB unplugged; register `0x00` at existing speed | `EIO`, 20 attempts, 773 ms |
| V2a speed change | Set 50,000 Hz | Driver returned success |
| V2a main attempt | Register `0x00` at 50 kHz | `EIO`, 186 attempts, 3,009 ms; lock then released |
| USB control | Wired CarPlay in the same boot | Certificate length 908; signature length 128; iOS reported `0xAA05` |
| V2b preflight | USB unplugged after control; new Bluetooth session | `EIO`, 20 attempts, 141 ms |
| V2b speed change | Set 50,000 Hz again | Driver returned success |
| V2b main attempt | Register `0x00` | `EIO`, 200 attempts, 1,400 ms; lock then released |

The probe did not reach later registers in either Bluetooth-side device test. The wireless adapter continued running. The positive USB control and negative probe attempts used different access paths; this comparison alone cannot assign the failure to chip power or reset state.
