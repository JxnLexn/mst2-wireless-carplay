# Phase F9 — SAL creates the required iAP2 services only on the USB path

- **Historical offline analysis:** 5 December 2026
- **Starting point:** [H1b crash diagnosis](../phase-p/p1-h1b-crash-cause.md)
- **Scope:** P0254T `sal.main` disassembly and the private USB session record; no vehicle change

The manager's `EAPService` pointer at `this+0x538` is initialized by `requestInitIAP2Connection` and deleted by `requestStopIAP2Connection`. The USB `CarplayConnector` issues those messages while registering the iPhone, then prepares the network and tells the HMI to start CarPlay. The stock P0254T firmware had no corresponding wireless branch. At AirPlay SETUP, `carPlayCreated` assumed the service and HMI configuration already existed; it dereferenced the null service pointer in H1b.

The analysis identified three candidate responses. **S1** would make the wireless path issue the same manager/HMI messages before SETUP. **S2** would extend the USB connector with a wireless branch. **S3** would guard the null dereference to prevent a restart, while separately providing the missing initialization. S1 was the preferred direction because it reused existing SAL services with less alteration to the USB state machine. At this stage the queue call path, HMI trigger, and behavior without `mm-ipod` were still open.

The Bluetooth iAP2 probe already ran outside SAL. Whether video, audio, input, and optional iAP2 features would work after this initialization remained a vehicle question. Wireless SETUP at the MIB receiver stayed paused while those questions were investigated offline.
