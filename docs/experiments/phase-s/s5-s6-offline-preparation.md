# Phase S5/S6: staged Part P integration and guest checks

**Prepared:** 6 December 2026. **Evidence:** selector simulation, host checks, and QNX 6.5 guest tests. **Vehicle status:** S5 and S6 had not been run by 10 December.

The installation script gained a separate one-boot selection of the combined Part S/Part P library for later S5 (pairing on the MIB, invitation from the Mac) and S6 (the MIB also sends the invitation). It verified inactive library replacement before any arming. Its `crypto` prerequisite remained read-only: the MIB's own crypto library still needed comparison before a vehicle trial. The source and vehicle-specific runner for these later stages remained private.

An exception-unwinding check in QNX exposed an important boundary. Exceptions passing through the trampolines for the SAL hooks were handled as expected once the library carried the required unwind tables. A sender allocation failure in a library worker still had no catch at that call site; process termination would select the original SAL on the next boot. The guest checks did not establish the MIB's runtime behavior.

The invitation path later passed QNX guest test T2g 15/15 with a substitute Bonjour service and a real loopback TCP receiver. The source code was the same combined library tested in the earlier [B1–B5 report](../phase-p/p-b1-b5-offline-build.md). The substitute did not prove that the MIB's mDNS daemon, Wi-Fi interface timing, or iPhone would behave the same way.

After [S4c](s4c-vehicle-session.md) on 10 December, the S5/S6 configuration was revised to include the known HMI identity and `Started`. The combined build gained the [P2b media layer](../phase-p/p2b-media-path-offline.md) and its later audio-port fix. Updating that combined binary on the vehicle was a separate future stage; S5/S6 were still untested on the MIB at the cutoff.

The 11 December follow-up reached [S5a](s5a-direct-mib-receiver.md) and then [S6a](s6a-autonomous-mib-session.md) on the vehicle.
