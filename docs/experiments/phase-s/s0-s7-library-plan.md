# Phase S: staged SAL integration plan

**Date:** 5 December 2026. **Status at this point:** draft, no Phase S vehicle stage approved or run. The later offline findings and builds are separate entries below.

G2c showed that the iPhone can complete transient pairing with a Mac receiver over the Golf hotspot. P1 showed that, behind that Mac pairing relay, the stock MIB AirPlay plug-in reached RECORD. H1b showed that SETUP can crash the SAL when the USB-only initialization path has not run. The plan therefore put SAL session setup first and native receiver pairing second. The Mac relay could supply pairing while the SAL path was investigated.

The proposed preloaded library had three bounded parts:

| Part | Purpose | Initially proposed switch |
| --- | --- | --- |
| Core | Load only in `sal.main`, inspect configuration, keep private logs free of credentials and keys | Always loaded when selected |
| S | Prepare HMI and manager state for a wireless session; guard `carPlayCreated`; clean up on session end | `patch`, `sal`, optional `started` |
| P | Later: pairing TXT, transient pairing, encrypted control channel and invitation | `txt`, `pair`, `invite` |

A one-boot start gate would load the library only when armed. A normal restart would select the original SAL. All vehicle stages required a read-only preflight, exact artifact and state checks, a separately approved activation, and a return-to-stock check.

The staged test sequence was designed to separate causes: S0 read-only baseline; S1 inactive installation; S2 load without patch; S3 patch and observe hooks without changing the session; S4 test SAL initialization behind the Mac relay; later S5–S7 add native pairing and invitation only after S4. The intended observations were manager state, HMI `startService`, AirPlay SETUP, image, audio, input, and reliable teardown. A missing HMI response, changed binary bytes, or a head-unit restart would stop the sequence.

The draft still had offline questions about the iAP2 endpoint, guarding a concurrent USB session, recovery when a control connection ends early, manager-object access, and whether `Started` was needed for display. Those were addressed in the [O1/O4](s-o1-o4-usb-and-connect.md), [O2/O3](s-o2-o3-manager-reset.md), and [O5](s-o5-started-display.md) entries before building Part S. The proposal itself was not a vehicle test result.
