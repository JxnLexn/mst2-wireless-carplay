# Phase P1 — prepare a Mac relay to the stock MIB receiver

- **Historical preparation:** 5 December 2026
- **Starting point:** [P plan](pairing-library-plan.md), [P0 core](p0-crypto-core.md), and [F3 USB pairing behavior](../phase-f/f3-usb-pairing-bits.md)
- **Status at this point:** Mac relay and test plan prepared; no P1 vehicle run yet

P1 asked how far the stock AirPlay 210.81 plug-in could run after pairing and control-channel decryption had been performed elsewhere. The Mac receiver would complete the transient pairing seen in G2c, decrypt iPhone requests, forward plaintext RTSP to the MIB receiver, and encrypt its replies. It would also discover port fields in binary SETUP plists and forward the corresponding TCP and UDP traffic. The MIB would see a plaintext control connection, similar to the proposed in-unit library, while no MIB file was changed.

The [public relay module and test](../../../tools/README.md#phase-p1-mac-relay) were checked with a synthetic iPhone client and synthetic MIB endpoint on one host. The **25/25** offline checks cover pairing, `/auth-setup` forwarding, a response split across encryption frames, unchanged SETUP plists, TCP and UDP port forwarding, long requests, wrong-code rejection, plaintext pass-through, and idle closure. The simulated forwarders used a +1000 port offset to coexist on one host; the historical vehicle relay used zero offset. Raw request bodies and plists were stored privately.

The first planned vehicle variant **H** attached the iPhone by USB to the Mac and put the Mac in the Golf hotspot. It could probe the MIB receiver's `/auth-setup`, `/info`, and SETUP path without a Bluetooth probe boot. Variant **W** would repeat the relay over the Golf hotspot after one V7c-1 boot. The questions remained whether the MIB had its needed SAL services without an attached USB phone, whether iOS changed media encryption after pairing, and whether the stock `/info` response would be accepted.

The historical plan required separate read-only and active checks. The next H0/H1 run produced the first real MIB response through this relay and revealed an additional failure after `RECORD`.
