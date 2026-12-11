# Phase G — compare receiver descriptions under one vehicle identity

- **Historical preparation:** 5 December 2026
- **Starting point:** [V7c-1 iOS sysdiagnose](../phase-c/v7c1-ios-sysdiagnose.md)
- **Status at this point:** Mac counterprobe prepared offline; no G vehicle run yet

The sysdiagnose showed iOS rejecting the stock MIB receiver as `Unsupported`, but did not identify the failing TXT attribute. G proposed a Mac receiver in the Golf hotspot with the **same advertised device ID** as the vehicle. In its `mib` variant it copied the stock receiver TXT values. In its `pairing` variant it changed the feature words to advertise pairing and added fresh `pi`/`pk` fields. The comparison would hold the vehicle identity and hotspot constant while varying the receiver description.

The initial plan used iPhone-led discovery after hotspot association and therefore did **not** send a control invitation. The Mac would log the first request if a connection arrived. Offline checks confirmed interface-scoped Bonjour advertising, the two TXT variants, and classification of a synthetic `POST /pair-setup` request. These checks established the probe's mechanics, not the iPhone's response.

The planned vehicle stages were a read-only stock-state check (G0), one-boot activation of the existing V7c-1 Bluetooth probe (G1), the `pairing` receiver comparison (G2a), the `mib` control comparison (G2b), and a restart to stock (G3). The later G2a result showed that the no-invitation assumption was insufficient; the iOS sysdiagnose clarified why. No Mac test receiver modified the MIB firmware.
