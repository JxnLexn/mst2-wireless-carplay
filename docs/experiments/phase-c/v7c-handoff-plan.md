# Phase V7c — plan the handoff after Bluetooth authentication

- **Historical plan:** 4 December 2026
- **Status at this point:** offline analysis and proposed V7c sequence; no V7c vehicle run
- **Precondition:** a separate V7b-2 test must first show successful Bluetooth MFi authentication

The V7a iPhone response accepted the Bluetooth iAP2 identification but reported three accessory features, without CarPlay. The USB reference showed that after successful authentication the iPhone requested Wi-Fi configuration (`0x5702`) and received `0x5703`. It did not join the hotspot during those earlier USB experiments. This left the wireless handoff as its own question after authentication.

The plan's first variant, **V7c-1**, would add the Wi-Fi transport capability to the identification and receive `0x4E0E`. After `AuthenticationSucceeded` (`0xAA05`), it would announce the Bluetooth component and connection updates, answer `0x5702` with the installed hotspot data as `0x5703`, and observe the iPhone's status messages. The hotspot credentials would be read at runtime and held in memory; logs would contain message IDs and outcomes rather than the values. The observed decision points were hotspot association, `_carplay-ctrl._tcp` availability, and the first request to the receiver.

Hypothesis **H11** was that a later iAP2 message absent from the older driver might trigger the CarPlay-network handoff. Candidates were `0x4E0E` and the `0x4300`/`0x4301` exchange. The latter also raised the separate receiver-pairing question because it can carry a public pairing key. The plan reserved a second variant, **V7c-2**, for that branch only if V7c-1 did not lead to association. These were alternatives to test, not demonstrated iOS requirements.

The planned probe still used one-boot selection, offline packet checks, private capture of any credentials, and a button restart back to the original adapter. At this point, neither the iPhone's Wi-Fi handoff nor the receiver's response had been established by a V7c vehicle run.
