# Redacted CarPlay Control API probe summary

Source: private invitation, receiver, and MIB AirPlay-log captures from 19 November 2026. Run labels follow the contemporaneous test notes. This summary retains response status, callback counts, and first request paths; device addresses, identifiers, and payloads stay in private storage.

| Start (CET) | Run | Invitation reply | Receiver callbacks | First receiver request | New MIB AirPlay lines |
| --- | --- | --- | ---: | --- | ---: |
| 21:02 | Car receiver over Golf hotspot | 200 OK | 0 | — | 0 |
| 21:04 | Mac test receiver over USB | 200 OK | 2 | POST /auth-setup | — |
| 21:05 | Mac test receiver with hotspot target | 200 OK | 1 | POST /auth-setup | — |
| 21:07 | Mac test receiver, Wi-Fi only | 200 OK | 0 | — | — |

The car-receiver row compares the MIB AirPlay log before and after the invitation. The other callback counts come from the Mac test receiver logs.
