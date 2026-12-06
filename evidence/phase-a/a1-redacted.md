# Phase A1 — redacted event summary

Source: private Mac capture from the single A1 run on 19 November 2026. This is a selected summary of the original `dns-sd`, invitation, and receiver logs, cross-checked against the project test record. Client and receiver addresses, service instance names, identifiers, and pairing keys are omitted.

| Capture | Selected event |
| --- | --- |
| Service discovery | iPhone CarPlay Control service available for the invitation |
| Invitation | `HTTP/1.1 200 OK` |
| Receiver | Two `GET /info` requests from another AirPlay client |
| Receiver | Zero iPhone callback connections within 40 seconds |
| Receiver | Zero `POST /pair-setup` and zero `POST /auth-setup` requests from the iPhone |

The invitation response records receipt of the control request. The receiver log records the absence of an iPhone follow-up in the observation window.
