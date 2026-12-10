# Phase E3a–E3b — preflight and inactive staging

- **Performed:** 21 November 2026, after [E3 offline preparation](e3-offline-preparation.md)
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T, UGZZF `X101A_D408`
- **Result:** the E3 copy was staged while the original wireless adapter remained selected

Following separate approval, E3a read the MIB state. The original wireless adapter ran from its stock path, no one-boot selection was present, and the E2 start gate was in place. Before E3b, the Mac sent 20 pings at each tested payload size of 56, 1,472, and 4,000 bytes to the Golf hotspot with no loss.

The historical private runner then uploaded the `wa.adfe` copy and a gate that recognized `adfe`. It checked SHA-256 after transfer, checked shell syntax, and moved the files into place. A dry-run selection with no `armed` file chose the original executable. E3b did not redirect the module's router table or start the E3 copy. The [redacted event record](../../../evidence/phase-e/e3-vehicle-redacted.md) captures those conditions without identifiers or raw logs.

The public [file-set builder](../../../tools/wcp-bt/make_install.py) prepares the equivalent selection files offline from user-supplied exact inputs. It does not access the vehicle. The live runner remains private because its access and recovery assumptions belong to this particular unit.
