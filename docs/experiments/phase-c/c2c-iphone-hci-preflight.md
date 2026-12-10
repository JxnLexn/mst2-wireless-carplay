# Phase C2c — iPhone HCI capture preflight

- **Performed:** 23 November 2026
- **Method:** read-only iPhone diagnostic capture during normal Bluetooth use with the original Golf wireless adapter

The preflight established that the iPhone's private diagnostic capture contained Bluetooth HCI and RFCOMM payloads. A local `tshark` decode recognized hands-free AT exchanges and phonebook OBEX traffic. In this stock run, the Golf opened RFCOMM channels 8 (hands-free), 13 (phonebook), and repeatedly 2 (message access). The capture did not show a stock connection to channel 1.

This made a later channel-1 attempt measurable from the iPhone side. It did not itself test V4 or establish what iOS would do with an iAP link. The diagnostic archive contains private phone data and remains outside this repository. [Redacted observations](../../../evidence/phase-c/c2c-hci-redacted.md) contain only protocol categories and channel numbers.
