# Phase G2b — the no-pairing-bits control is ambiguous

- **Historical vehicle run:** 5 December 2026, same one-boot session after G2c
- **Starting point:** [G2c transient pairing](g2c-transient-pairing.md)

About three minutes after G2c, the Mac advertised a receiver with the stock MIB feature words and no `pi`/`pk`. It used the same vehicle device ID and sent a control invitation, which received `200 OK`. The iPhone connected twice and sent `POST /pair-setup` M1 each time. This contradicted the expected “no connection” outcome for the stock-like description.

The result could not isolate the effect of feature bits because G2c had already created a pairing-capable endpoint with that device ID. iOS might have kept that endpoint and only re-resolved its address and port. The test receiver did not answer the two M1 requests. G2b alone was not a valid fresh-endpoint control.
