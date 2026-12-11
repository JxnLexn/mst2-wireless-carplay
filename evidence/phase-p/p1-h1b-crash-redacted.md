# P1 H1b redacted crash evidence

This is a paraphrased sequence from the private persisted SAL session record and core. The core file, addresses identifying devices, network traffic, MFi response, and raw log are not published.

| Step | Evidence |
| --- | --- |
| 1 | MFi-SAP request succeeds and the receiver answers `/auth-setup` with `200 OK`. |
| 2 | First SETUP reaches SAL; session registration and initial mode setup begin. |
| 3 | SAL logs `Connect iAP2 driver to [] failed`, showing an empty iAP2 path. |
| 4 | `sal.main` faults with SIGSEGV at `0x1872ac`; the core shows a null object pointer before a virtual call in `carPlayCreated`. |
| 5 | The head unit restarts under the service supervisor. |

The register and disassembly check supported a missing service object as the crash cause. This record does not show a complete wireless session.
