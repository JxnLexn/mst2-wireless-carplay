# Phase O1 — locate the AP template path

- **Analyzed:** 20 November 2026, offline against the `X101A_D408` module image
- **Question:** where are beacon and probe-response bytes constructed and handed to the radio?
- **Vehicle action:** none in O1

The [O0 plan](o0-volatile-ie-plan.md) required a frame-construction path before choosing an insertion point. The analysis used the [SH-2A inspection helper](../../../tools/re/ugzzf_sh.py) and the Flash-to-RAM copy map checked by [D2](../phase-d/d2-d3-read-result.md). The function roles below are inferred from disassembly and CSR message layouts; the image has no symbols for these routines.

## Observed path in the image

1. The AP manager builds a beacon at `0x182b50f8` and a probe response at `0x182b4968`. It first assembles frame fields in a temporary structure. Vendor elements are entries in a list; the beacon builder adds a WMM Parameter element when the AP configuration enables WMM. That matches the earlier [WMM capture](../phase-w/w2-w4-wmm-capture.md).
2. The builders compute the packed frame length and allocate a heap buffer of that length. The resulting template has no spare area for an extra IE.
3. The AP manager sends `MLME-ADD-TEMPLATE.request` (`0x0318`). Depending on its state, the request carries the beacon alone (FrameType 1) or the beacon and probe response (FrameType 3).
4. The common RAM send path at `0x1c114bb8` wraps the signal and its data buffers in a `CsrWifiRouterCtrlHipReq` message (class `0x0401`, type 1) addressed to the router task. At that point the frame bytes, their lengths, and their heap pointers are present together before the router passes them to the UniFi side.

The builder routines themselves are in Flash. The router request is therefore the candidate point for a **volatile** change. A candidate handler would have to allocate a larger buffer, preserve the original frame, append the IE, and update the pointer and length for each template it changes. These were design implications, not a working patch at O1.

## Limits carried forward

The actual FrameType used during a Golf AP start had not been determined. FrameType 1 may require handling a separate probe-response path. The treatment of the packed signal's DATAREF length by the downstream router also remained open. O2 next examined whether the router offered a single-word entry point; O1 alone did not authorize a RAM write or show an iPhone response to the IE.

The public helper contains no OEM image bytes. Full disassembly and the module image remain private.
