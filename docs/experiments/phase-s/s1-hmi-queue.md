# Phase S1: trace the HMI sender queue

**Date:** 5 December 2026. **Evidence:** offline disassembly of P0254T `sal.main` and `libtsd.connectivity.common.so`. **Vehicle status:** the proposed independent sender had not been exercised on the MIB.

The `CarplayConnector` obtains a queue function through the `ApplicationLinkManagerImpl` singleton. A one-time guard at `0x36fef8` controls the queue function at `0x36fefc`; the connector stores its address in a `CommunicationSender`. The queue function forwards each message to `itc::Worker::sendEvent`. That function locks a mutex, appends the message to a deque, unlocks, then signals the worker semaphore. This establishes that producers may enqueue messages from another thread; the HMI communication worker handles them in its own thread.

The proposed library can therefore wait until the singleton guard is set, create its own `CommunicationSender` with the same queue function, and send `Connected`, `Started`, and `Disconnected` without capturing or changing the connector object. The planned calls use SAL states 3, 4, and 1 respectively. This superseded the constructor-hook idea in the preceding H-A analysis. It did not establish the HMI's response on the vehicle.

The connector remains idle during this proposed path. That distinction matters for teardown: the sender must also report `Disconnected` so the HMI can start a later wireless session. See the [subsequent teardown analysis](s1-wireless-teardown.md).
