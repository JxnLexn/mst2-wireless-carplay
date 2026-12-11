# Phase P1 H1b — locate the SAL null-pointer crash

- **Historical diagnosis:** 5 December 2026
- **Starting point:** [H1b MIB restart](p1-h1b-mib-restart.md)
- **Method:** read-only collection of the persisted session record and SAL core, followed by offline disassembly

The saved session record showed `/auth-setup` succeeded despite I²C warnings. At the first SETUP, SAL created and registered the AirPlay session, then logged `Connect iAP2 driver to [] failed` with an empty path. A little over a second later, `sal.main` faulted with SIGSEGV at `0x1872ac`, and the head unit restarted. The [redacted evidence summary](../../../evidence/phase-p/p1-h1b-crash-redacted.md) retains the relevant order without the private core or device identifiers.

The core and disassembly placed the fault in `CarPlayManager::carPlayCreated`. After a failed attempt to connect the iAP2 driver, the function still dereferenced a second object at manager offset `+0x538`. That pointer was null without a prior USB iPhone enrollment. The instruction sequence had no null check. The crash therefore came from a missing SAL service object, not from a failed Wi-Fi packet or from the Mac relay's cryptography.

This explained why H1 had reached RECORD: its recent USB session still left some SAL state alive. In H1b that state had been torn down before the wireless SETUP, exposing the null dereference. The earlier HID-timing hypothesis was incomplete. Because `sal.main` is supervised with a global restart policy, its crash restarted the full head unit.

The immediate next work was offline. The project suspended further wireless SETUP at the stock MIB receiver until a guarded initialization path could be identified and tested in stages.
