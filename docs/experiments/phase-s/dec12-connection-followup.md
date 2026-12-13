# 12 December: USB handoff, reconnection and session gaps

**Performed:** 12 December 2026 in several separate Golf runs. **Evidence:** driver observations and selected MIB/SAL event sequences. The runs used different test configurations; their outcomes are reported separately.

## USB and Wireless CarPlay

In a follow-up library run, the driver confirmed a switch from Wireless CarPlay to USB and a return to Wireless CarPlay after unplugging. Projection returned in both directions. Music paused at both switches and resumed after a manual Play action. The tested implementation did not send an automatic Play command, and the source of the pause remains open.

During a separate one-boot music observation, an invitation received HTTP 200 but no wireless session followed. USB startup initially also failed while the iPhone's Wi-Fi was on; after Wi-Fi was turned off and the cable was reconnected, USB CarPlay started. The recorded USB/Wireless/USB/Wireless transport sequence showed music continuing in some transitions and remaining paused after the driver deliberately paused it in another. The expected music-state marker was absent, so those continuations cannot be credited to the proposed music feature. An ensuing control start without that test option started Wireless CarPlay automatically. The cause of the earlier failed start remains undetermined.

Another USB-removal run showed the MIB inviting the iPhone about five seconds after unplugging. The iPhone connected about two seconds later, but the expected event channel did not follow the first setup and the session ended. One later diagnostic invitation from the Mac reached picture data. This supports a bounded retry experiment; it does not identify why the event channel was missing.

## A longer Wi-Fi pause

After the iPhone's Wi-Fi was switched off and back on, it rejoined the Golf hotspot but the MIB did not send a new invitation. A single diagnostic invitation from the Mac received HTTP 200 and restored the CarPlay picture without a cable or MIB restart. The worker had already marked the known control service as handled. The observation identifies a missing automatic re-invitation in this state; it does not show that every interrupted session has the same cause. The proposed remedy was then [tested offline](dec12-reconnection-offline.md).

## Two unexplained session ends

In two other records, the picture channel ended first. Local UDP send errors followed 11–28 ms later; the wireless session and HMI then closed. No regular `TEARDOWN` was visible in the selected intervals. Both runs had a Mac in the Golf hotspot and read-only MIB queries; the two runs also differed in their wireless configuration. These observations establish event order, not the cause of the picture-channel end or a general stability rate.

Together, the 12 December vehicle tests confirm that integrated Wireless CarPlay works and that USB/Wireless transitions can work. Reliable reconnection after every interruption and the reason for the intermittent session ends remained open at the cutoff. [Selected redacted event summaries](../../../evidence/phase-s/dec12-redacted.md) preserve the tested sequence.
