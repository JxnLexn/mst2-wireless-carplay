# Phase S1 — trace the SAL initialization message and guard entry

- **Historical offline analysis:** 5 December 2026
- **Starting point:** [F9 USB-only initialization](f9-sal-usb-initialization.md)
- **Status at this point:** disassembly and design; no hook built or run on the MIB

The USB connector sends `requestInitIAP2Connection` through `CarPlaySender`, which allocates an internal `IConnectCarplay` message and queues it to the manager. The private USB session record showed initialization, stop, HMI service start, initial-mode setup, session registration, and the H1b fault in the same manager thread. A guard at `carPlayCreated` could therefore call the manager's initialization method directly in that thread before the null `EAPService` dereference. The proposed guard would leave normal USB sessions alone and end the wireless SETUP safely if the service still failed to appear.

This was **Schutzhaken G**, an unbuilt S1/S3 design. Its proposed entry was the start of `carPlayCreated` at `0x1871cc` in the fixed-address `sal.main` executable. At this stage the design still called the argument a device ID; later tracing showed that the USB sender actually passes a fixed `/dev/usb/iAP2` service path. The QNX text-patching method, HMI start trigger, and teardown path also remained open until the subsequent offline investigations.

The manager service alone would not prove picture, audio, or HID. The HMI had to receive a proper connection state and supply its real display configuration before the receiver could show CarPlay.
