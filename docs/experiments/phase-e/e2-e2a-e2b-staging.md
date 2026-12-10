# Phase E2a–E2b — preflight and inactive staging

- **Performed:** 20 November 2026, after [offline preparation](e2-offline-preparation.md)
- **Platform:** 2016 Golf 7 Variant, MIB2 Standard P0254T, UGZZF `X101A_D408`
- **Result:** the E2 copy was staged but not selected; the original wireless adapter continued to run

Following separate approval, E2a read the MIB status. It showed the original wireless-adapter executable running from its stock path and no one-boot selection file. The previously installed start gate was inactive.

Before transferring the larger E2 copy, the Mac sent 20 pings at each tested payload size of 56, 1,472, and 4,000 bytes to the Golf hotspot with no loss. This preflight mattered because larger transfers had failed intermittently during the preceding O8 staging attempts.

In E2b, the historical private runner transferred `wa.adfc` and a gate that recognized `adfc`, checked their SHA-256 values after upload, checked shell syntax, and moved them into place. A dry-run selection with no `armed` file chose the original executable. There was no E2 code write in this stage. The [redacted event record](../../../evidence/phase-e/e2-vehicle-redacted.md) retains the observed sequence without private binaries, raw RAM windows, or device identifiers.

The published [offline file-set builder](../../../tools/wcp-bt/make_install.py) can prepare the equivalent file selection from locally supplied exact inputs. It does not connect to a vehicle. The live runner remains private because it carries device-specific access and recovery assumptions.
