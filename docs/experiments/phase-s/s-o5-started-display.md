# Phase S: O5 `Started` and HMI persistence

**Date:** 5 December 2026. **Evidence:** offline decompilation of the P0254T HMI package. **Vehicle status:** the wireless HMI display behavior was not tested.

The HMI starts the CarPlay service on the earlier `Connected` event. Its later `Started` event updates the selected-device display and recent-device persistence. Without a matching USB device entry, the handler falls back to the last preconnected device; if none exists, it can create an empty placeholder. Persisting that placeholder could displace a useful recent-device entry. The source reconstruction also showed an unusual match flag in the search loop; a decompiler artifact could not be excluded.

`Disconnected` without a preceding `Started` still resets the HMI to idle and clears the connection condition. The Phase S design therefore made `Started` opt-in through a `started` switch and planned the initial S4 check with the switch off. The remaining vehicle question was whether the visible HMI UI would omit a useful name or state even while picture, audio, and input worked.
