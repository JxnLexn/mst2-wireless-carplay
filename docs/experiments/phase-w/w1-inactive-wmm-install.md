# Phase W1 — prepare WMM without selecting the probe

- **Performed:** 20 November 2026, approved vehicle installation
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T
- **Result:** the WMM copy and an updated one-boot start gate were staged; the original wireless adapter continued to run

[Phase C2b](../phase-c/c2b-peer-data-path.md) verified the general SPP data path. Phase W then addressed a separate WLAN observation: the Golf hotspot did not advertise WMM, and the iPhone had associated as a non-HT station in the earlier capture. The P0254 AP-start request carried EDCA values but had its `wmmEnabled` field set to zero.

## Probe prepared offline

The WMM extension hooks the final EDCA `memcpy` in `WlanEngine::NmeApStartReq` at `0x155814`, immediately before AP-start message `0xA503` is sent. It copies the original eight bytes, checks the message shape, logs the EDCA sets, and sets `wmmEnabled` at offset `0x73`. It has no Bluetooth hook. The public [source](../../../tools/wcp-bt/wcp_wmm.c) and [P0254 profile](../../../tools/profiles/p0254t-wa-wmm.json) reconstruct this historical variant from the retained prototype. The public builder makes a patched copy only from a user-supplied exact P0254 executable and writes it outside the repository.

The historical validation applied a minimum AIFS of 2 to **both** EDCA sets. AP-owned video and voice entries legitimately had AIFS 1, so that validation replaced all eight EDCA entries with the station defaults during the vehicle run. The public source preserves this behavior for an accurate reconstruction. It is not a corrected production WMM implementation.

## W1 vehicle installation

After the user approved W1, the private runner uploaded the WMM executable copy and an updated gate under temporary names, checked their hashes and the gate's shell syntax, and atomically moved them into place. There was no `armed` selection. The gate's dry-run decision remained **stock**, so the original wireless adapter continued to run. The [redacted W1 record](../../../evidence/phase-w/w1-offline-and-install-redacted.md) keeps the offline build and vehicle installation distinct.

The public [gate](../../../tools/wcp-bt/install/run.sh) now recognizes a one-boot `wmm` selection alongside `probe` and `restore`. Its dummy-executable host test confirms that an absent selection starts the original and a selected `wmm` copy is consumed. The public build differs in bytes from the historical privately installed WMM copy because comments and log text were translated. [Offline verification](../../../evidence/phase-w/w1-offline-and-install-redacted.md) records the current public build checks.

W1 established an inactive installation path. The live WMM behavior was measured in W2–W4, after a separate approval.
