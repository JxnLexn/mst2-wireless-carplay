# SAL selector recovery path

**Analyzed:** 9 December 2026. **Evidence:** firmware and startup analysis. **Vehicle status:** the failure scenario itself was not induced on the car.

The earlier one-boot selector was meant to return to the original SAL after an experimental crash or restart. Offline analysis clarified the more severe case in which the selector script or service configuration itself fails: `restart global 3` permits at most three automatic unit restarts before the service is left stopped. Its counter survives those restarts. On the fourth start, the HMI and other services may continue while SAL and CarPlay remain unavailable.

The MIB STD2 Toolbox's green-menu scripts run through the HMI process rather than SAL, so that interface is a possible rollback route even when SAL is down. Whether the green menu remains reachable in that exact failure mode was **not tested**. The previously documented configuration backup, verified upload, dry selection, one-boot marker, and button-restart return to the original service remain the primary controls. A script or configuration failure needs a separate recovery decision; a routine wireless-session test does not prove that case safe.
