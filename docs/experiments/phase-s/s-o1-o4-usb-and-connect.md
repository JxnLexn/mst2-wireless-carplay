# Phase S: O1/O4 USB-session and iAP2 checks

**Date:** 5 December 2026. **Evidence:** offline P0254T `libiap2client.so.1` disassembly plus private USB/H1b logs. **Vehicle status:** the proposed wireless behavior was not tested.

**O4, connection latency:** `iap2_connect` allocates a small object and calls `open(path, flags)`. It performs its message send only after `open` succeeds. When `mm-ipod` is absent, `/dev/usb/iAP2` is absent, so path lookup should fail promptly. H1b already logged a failed iAP2 connection with an empty path before the separate null-`EAPService` crash. The analysis removed the proposed extra patch inside `iap2_connect`; this remained an offline conclusion pending MIB timing evidence.

**O1, USB ownership:** in observed USB sessions, `mm-ipod` starts and creates `/dev/usb/iAP2`, the manager moves `Idle → Connecting`, then `Connected`. The proposed wireless library should check that the path is absent before reporting wireless `Connected`, and that the manager is idle. During a wireless session it should watch for the path to appear and close the wireless control connection if USB starts. A session with an existing `EAPService` should pass through the guard unchanged.

A read-only S0 vehicle check was planned to verify that `/dev/usb/iAP2` appears with a running `mm-ipod` and disappears without it. Simultaneous USB insertion during a wireless session, and the HMI's response to two overlapping connection reports, remained untested. S4 therefore excluded USB insertion during its wireless run.
