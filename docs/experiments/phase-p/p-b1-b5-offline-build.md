# Part P B1–B5: pairing, Bonjour, and invitation

**Prepared:** 6 December 2026. **Evidence:** host tests, static checks, and QNX 6.5 guest tests. **Vehicle status:** the Part P library was not activated on the head unit in these stages.

Part S handled the SAL session path. Part P added the receiver side in a separate `wcp_sp.so` build so the earlier vehicle stages could continue using the smaller `wcp_s.so`. The combined build was designed to handle transient `/pair-setup` (M1–M4), decrypt and re-encrypt the subsequent control channel, and pass ordinary USB requests through. It tracked only the bounded wireless control connections identified by Part S. The plugin's nonblocking `select`/read pattern required the library to report already-decrypted buffered bytes as readable.

| Step | Purpose | Historical check |
| --- | --- | --- |
| B1–B3 | Pairing and encrypted control-channel socket wrappers | Host T5 58/58; QNX guest T2e 17/17; static T4 117/117 |
| B4 | Pairing-capable `_airplay._tcp` TXT on the Wi-Fi interface while preserving the original TXT on other interfaces | Host T7 89/89; QNX guest T2f 6/6 |
| B5 | Browse the iPhone's control service on Wi-Fi and send one bounded CarPlay invitation per appearance | Host T8 61/61; QNX guest T2g 15/15 |

B4 generated a receiver pairing identity for the Wi-Fi announcement; its planned vehicle path stores that material in private device storage. The library did not log keys or identifiers. B5 used the receiver's own advertised device ID and bounded DNS resolution, TCP connection, and retries. The QNX guest exercised its actual TCP path through a Bonjour substitute; the MIB's `mdnsd` did not run in that guest. A real iPhone accepting the MIB-originated invitation, mDNS behavior on the vehicle's Wi-Fi, and the MIB's own crypto library remained vehicle gates.

The source and full tests for this later build were still private at the 10 December cutoff. The public [P0 crypto-core report](p0-crypto-core.md) and [Phase S first source snapshot](../phase-s/s-offline-library-build.md) cover earlier, separately published components.
