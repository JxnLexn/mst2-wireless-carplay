# F2/E5 and P2b: media translation prepared offline

**Prepared:** 9 December 2026. **Evidence:** P0254T receiver disassembly, host tests, and QNX 6.5 guest tests. **Vehicle status:** the new media path was not yet exercised by an iPhone on the car.

The stock receiver's screen path expects AES-CTR even when the stream setup omits an encrypted key: it derives a screen key from a zero-initialized session secret. The paired iPhone path was expected to send ChaCha20-Poly1305 media. That meant a successful control session alone would not demonstrate a usable picture. The F2/E5 analysis identified the receiver's screen security hook and socket calls as translation points. The iPhone's exact behavior was still a hypothesis until the later S4 vehicle test.

Two distinct translation implementations were prepared:

| Path | Prepared behavior | Historical offline result |
| --- | --- | --- |
| Mac relay for S4 | Read stream setup, translate paired screen, audio, microphone, and events traffic; re-encrypt screen data for the stock receiver's AES-CTR path | Host `test_ap_proxy.py` 47/47; disabling translation failed eight controls |
| Combined MIB library for future S5/S6 | Observe setup on the decrypted control channel, assign stream sockets, translate screen/events/audio/microphone traffic, and bypass the receiver's screen AES only for a paired wireless session | Host T10 51/51; static T4 127/127; QNX guest T2j 13/13 |

QNX guest test T2k then exercised the unchanged combined library through a complete synthetic paired session: M1–M4, control requests, event frames, image frames, audio packets, microphone data, and teardown passed 56/56 checks. The simulated phone ran outside QNX and used an independent pairing implementation. Bonjour, the real iPhone, the actual MIB receiver, and in-car CPU load were not part of that test. The complete combined source and private guest inputs were not published at this cutoff.

**10 December revision:** S4c showed that iOS creates a new audio port when changing between music and Siri. The future MIB media layer was adjusted to replace the oldest entry when its bounded role table fills; host T10 passed 55/55, the installer simulation T6 passed 103/103, and static T4 remained 127/127. This revision was offline work for a later S5/S6 run.

The S4 and S4c vehicle results later tested the **Mac relay** against iOS and the stock receiver. They did not validate the combined MIB library's media translation on the vehicle.

The combined MIB media path was subsequently tested in [S5a](../phase-s/s5a-direct-mib-receiver.md) and [S6a](../phase-s/s6a-autonomous-mib-session.md) on 11 December.
