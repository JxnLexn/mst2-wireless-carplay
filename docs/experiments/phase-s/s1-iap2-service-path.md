# Phase S1: resolve the iAP2 service-path argument

**Date:** 5 December 2026. **Evidence:** offline disassembly of P0254T `sal.main`. **Vehicle status:** the wireless use of this path and the absence of `mm-ipod` were untested.

The argument passed to `requestInitIAP2Connection` during a USB CarPlay start is the fixed string `/dev/usb/iAP2`. It names the endpoint provided by `mm-ipod`; it is not an iPhone identifier. The connector starts `mm-ipod` with the USB transport, I²C authentication device, iAP2 configuration, and `-m /dev/usb/iAP2`, then passes that same fixed path to the CarPlay manager. Only the USB transport path is device-specific in this startup call.

The manager stores the string and constructs an `EAPService`. It does not open the driver at that point. Later, `carPlayCreated` calls `iap2_connect` with the stored path and starts the EAP service. Disassembly shows that a failed `iap2_connect` logs an error and continues. With no USB iPhone, `mm-ipod` would not provide that endpoint; the exact return latency and behavior of the EAP thread on the vehicle remained open.

The proposed guard can pass the existing global string to the manager, avoiding a fabricated path. The HMI status message has a separate 32-bit device ID. This finding corrected the earlier interpretation that the iAP2 argument itself was the device ID.

At this point the QEMU patch mechanism, HMI startup route, manager initialization, and teardown path had been mapped offline. None of those together established a working wireless picture, sound, or input on the MIB.
