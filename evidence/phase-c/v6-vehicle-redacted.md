# V6 — selected, redacted vehicle events

This summarizes the private 23 November 2026 record. It is not a verbatim MIB or iPhone log. Bluetooth addresses, raw RFCOMM payload dumps, diagnostic archives, phone data, and proprietary binaries are excluded.

| Stage | Observed event |
| --- | --- |
| V0 | Original WA running after restart; no `armed` marker or probe lines |
| V1 attempt 1 | Upload timed out, leaving an incomplete temporary file; staged V5 copy unchanged |
| V1 attempt 2 | V6 copy uploaded, hashed, renamed, and left inactive |
| V2 entry | Message-profile request replaced with SPP; iPhone answered iAP2 detection on channel 1 |
| Link SYN | iPhone returned SYN+ACK acknowledging sequence number `0x24` |
| Link ACK | Golf sent one ACK with the iPhone sequence number; module confirmation status zero |
| iPhone link state | `accessoryd` reported `Connected: 1` |
| Next request | iPhone sent `StartIdentification` (`0x1D00`) and repeated it approximately every two seconds; V6 sent no reply |
| Other services | SPP, hands-free, audio, and phonebook remained connected in the observed window |
| V3 | Later button restart selected the original WA; V6 copy inactive |

This establishes a Bluetooth iAP2 link in the tested conditions. Identification and authentication were later work.
