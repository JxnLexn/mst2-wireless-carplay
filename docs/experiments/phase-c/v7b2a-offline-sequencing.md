# Phase V7b-2a — serialize the radio transfers

- **Historical preparation:** 5 December 2026
- **Starting point:** [V7b-2 radio result](v7b2-v2-v3-radio-result.md)
- **Status at this point:** corrected and verified offline; no V7b-2a vehicle run yet

V7b-2's second transfer failed because it issued a new `0x6200` before the radio module confirmed the previous one. V7b-2a holds a send-pending marker after each transfer and releases the next chunk or packet only after its `0x6200` confirmation. The rule applies to every send. If no confirmation arrives within 2,000 ms, or the module reports an error, the probe stops sending for that session. A new SPP session resets the marker.

The synthetic host now models a module that rejects an unconfirmed second transfer with status 7. It checks certificate transfer in two chunks, send confirmation order, a shortened 32-byte chunk variant, disconnects during a transfer, and missing confirmations. The historical offline suite passed **187/187** checks. Reverting to the older send path caused 46 failures and reproduced the status-7 behavior. The [public reconstruction](../../../tools/README.md#phase-v7b-2a-serialized-radio-transfers) also passes 187/187 with synthetic data. A private P0254T build passes the structural verifier with four reviewed hooks and unchanged original bytes elsewhere.

The historical patched executable and private coprocessor output are not included. The next vehicle stage would establish whether the two certificate chunks and subsequent MFi authentication succeed over Bluetooth.
