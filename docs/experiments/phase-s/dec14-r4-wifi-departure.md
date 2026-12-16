# 14 December: detect Wi-Fi departure and end the stale session

**Performed:** offline diagnosis, two passive vehicle checks, a one-boot active check and a persistent start on 14 December 2026. **Purpose:** let the normal reconnection path begin sooner after the iPhone leaves the Golf hotspot.

## Why the first R4 attempts stayed passive

Earlier R4 checks could not confidently match the wireless CarPlay peer to the participant reported by the VW network service. The network service supplies a 48-bit station address as a **decimal** string; the first observer expected hexadecimal text. The original rule also depended on a negative network-cache entry that did not reliably appear after a real departure.

The revised observer matched the peer while the session was active, then required a valid VW participant list without that peer and three seconds with no new session data. New traffic, a renewed participant match, USB activity or normal teardown cancelled the early close. The observation path recorded what the rule *would* do without changing the session.

In the first passive Golf check, one session remained silent because an iOS picture-stream `TEARDOWN` had disabled the observer for the rest of the session. That was corrected offline. The second passive check recognized both observed departures and projected an end roughly 15–17 seconds earlier than the stock timeout. Neither passive check actually shortened the session.

## Active vehicle result

The subsequent one-boot active R4 variant ended two wireless sessions about 3.5–4 seconds after I disabled iPhone Wi-Fi, instead of the roughly 18–20 seconds seen in the compared passive runs. After Wi-Fi returned in the first sequence, the MIB invited the iPhone and a new session began about 4.2 seconds later. No false early close appeared while the connection remained active in these observed runs. A picture-stream rebuild during a session was not exercised in this active vehicle test.

R4 was then selected for persistent operation. Its first checked start loaded the intended HMI and SAL components, both wireless watchers were stable, and the R4 rule ended a session three seconds after the participant departure message. A later offline check found that this intermediate R4 starter bypassed a separate HMI readiness retry. [Wireless CarPlay 1.0](dec14-dec16-wireless-carplay-1-0.md) integrated that start decision with the other services.

## Boundary

R4 observes the Golf's participant list and received CarPlay data. The observed quick end and return establish the path for the tested iPhone and unit. False-positive behavior across many devices, very short interruptions and longer everyday use require continued observation. [Selected event summaries](../../../evidence/phase-s/dec13-dec16-redacted.md) retain the distinction between passive and active tests.
