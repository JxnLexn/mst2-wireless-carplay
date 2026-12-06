// macOS SPP peer used for the Phase C2b transmit/receive path check.
//
//   spp_peer info    <address>
//   spp_peer sdp     <address>                 (service discovery)
//   spp_peer connect <address> [--channel N] [--seconds S] [--send HEX] [--log FILE]
//
// connect looks up the iAP2 accessory UUID through SDP (or uses --channel), opens
// RFCOMM, timestamps received bytes, and sends at 3 s and 10 s.
// Default payload: ASCII "WCP-MAC-TEST\n"; --send none sends nothing.
//
// Build as an app so macOS can request Bluetooth permission for this process:
//   python3 tools/spp-peer/build.py --output /path/to/private-output
import Foundation
import IOBluetooth
import Darwin

let iap2UUID: [UInt8] = [0x00, 0x00, 0x00, 0x00, 0xDE, 0xCA, 0xFA, 0xDE,
                         0xDE, 0xCA, 0xDE, 0xAF, 0xDE, 0xCA, 0xCA, 0xFF]

var logFile: FileHandle?
let fmt: DateFormatter = { let f = DateFormatter(); f.dateFormat = "HH:mm:ss.SSS"; return f }()

func log(_ s: String) {
    let line = "\(fmt.string(from: Date())) \(s)"
    print(line)
    fflush(stdout)
    logFile?.write((line + "\n").data(using: .utf8)!)
}

func hex(_ b: [UInt8]) -> String { b.map { String(format: "%02X", $0) }.joined(separator: " ") }

func ascii(_ b: [UInt8]) -> String {
    String(b.map { (0x20..<0x7F).contains($0) ? Character(UnicodeScalar($0)) : "." })
}

func parseHex(_ s: String) -> [UInt8]? {
    let c = s.replacingOccurrences(of: " ", with: "").replacingOccurrences(of: ":", with: "")
    guard c.count % 2 == 0 else { return nil }
    var out: [UInt8] = []
    var i = c.startIndex
    while i < c.endIndex {
        let j = c.index(i, offsetBy: 2)
        guard let v = UInt8(c[i..<j], radix: 16) else { return nil }
        out.append(v)
        i = j
    }
    return out
}

func spin(_ seconds: Double, until cond: () -> Bool = { false }) {
    let end = Date().addingTimeInterval(seconds)
    while !cond() && Date() < end {
        RunLoop.current.run(mode: .default, before: Date().addingTimeInterval(0.05))
    }
}

func fail(_ s: String) -> Never {
    log("ERROR: \(s)")
    exit(1)
}

final class SDPWaiter: NSObject {
    var done = false
    var status: IOReturn = 0
    @objc func sdpQueryComplete(_ device: IOBluetoothDevice!, status: IOReturn) {
        self.status = status
        done = true
    }
}

final class Channel: NSObject, IOBluetoothRFCOMMChannelDelegate {
    var opened = false, closed = false
    var openStatus: IOReturn = 0
    var rxPackets = 0, rxBytes = 0
    func rfcommChannelOpenComplete(_ ch: IOBluetoothRFCOMMChannel!, status error: IOReturn) {
        openStatus = error
        opened = true
        log("RFCOMM open, status \(String(format: "0x%08X", error)), MTU \(ch?.getMTU() ?? 0)")
    }
    func rfcommChannelData(_ ch: IOBluetoothRFCOMMChannel!, data p: UnsafeMutableRawPointer!, length n: Int) {
        let b = [UInt8](UnsafeBufferPointer(start: p.assumingMemoryBound(to: UInt8.self), count: n))
        rxPackets += 1
        rxBytes += n
        log("RX #\(rxPackets) \(n) bytes: \(hex(b))  |\(ascii(b))|")
    }
    func rfcommChannelClosed(_ ch: IOBluetoothRFCOMMChannel!) {
        closed = true
        log("RFCOMM closed")
    }
}

func uuidString(_ u: IOBluetoothSDPUUID) -> String {
    let d = u as Data
    let b = [UInt8](d)
    if b.count == 2 { return String(format: "0x%04X", (Int(b[0]) << 8) | Int(b[1])) }
    if b.count == 4 { return String(format: "0x%08X", (Int(b[0]) << 24) | (Int(b[1]) << 16) | (Int(b[2]) << 8) | Int(b[3])) }
    return hex(b).replacingOccurrences(of: " ", with: "")
}

func uuidList(_ rec: IOBluetoothSDPServiceRecord) -> [String] {
    // Attribute 0x0001 ServiceClassIDList contains the UUIDs.
    guard let el = rec.getAttributeDataElement(1) else { return ["(no 0x0001)"] }
    if let u = el.getUUIDValue() { return [uuidString(u)] }
    guard let arr = el.getArrayValue() else { return ["(type \(el.getTypeDescriptor()))"] }
    return arr.compactMap { ($0 as? IOBluetoothSDPDataElement)?.getUUIDValue().map(uuidString) }
}

func rfcommChannel(_ rec: IOBluetoothSDPServiceRecord) -> UInt8? {
    var ch: BluetoothRFCOMMChannelID = 0
    return rec.getRFCOMMChannelID(&ch) == kIOReturnSuccess ? ch : nil
}

func device(_ addr: String) -> IOBluetoothDevice {
    guard let d = IOBluetoothDevice(addressString: addr) else { fail("Invalid address \(addr)") }
    return d
}

func info(_ d: IOBluetoothDevice) {
    log("Device \(d.addressString ?? "?") name \(d.name ?? "-") paired \(d.isPaired()) connected \(d.isConnected()) class \(String(format: "0x%06X", d.classOfDevice))")
}

func sdp(_ d: IOBluetoothDevice) -> [IOBluetoothSDPServiceRecord] {
    if !d.isConnected() {
        log("Opening base ACL connection...")
        let c = d.openConnection()
        log(String(format: "openConnection 0x%08X, connected %@", c, d.isConnected() ? "yes" : "no"))
    }
    let w = SDPWaiter()
    log("Querying SDP...")
    let r = d.performSDPQuery(w)
    if r != kIOReturnSuccess { fail(String(format: "performSDPQuery 0x%08X", r)) }
    spin(30) { w.done }
    if !w.done { fail("No SDP response in 30 s") }
    if w.status != kIOReturnSuccess { fail(String(format: "SDP status 0x%08X", w.status)) }
    let recs = (d.services as? [IOBluetoothSDPServiceRecord]) ?? []
    log("SDP data timestamp \(d.getLastServicesUpdate().map { fmt.string(from: $0) } ?? "?")")
    log("SDP: \(recs.count) records")
    for (i, rec) in recs.enumerated() {
        let ch = rfcommChannel(rec).map { "RFCOMM \($0)" } ?? "no RFCOMM"
        log("  [\(i)] \(rec.getServiceName() ?? "-") | \(ch) | \(uuidList(rec).joined(separator: ", "))")
    }
    return recs
}

func connect(_ d: IOBluetoothDevice, channel: UInt8?, seconds: Double, payload: [UInt8]) {
    var id = channel
    if id == nil {
        let want = IOBluetoothSDPUUID(bytes: iap2UUID, length: 16)
        let recs = sdp(d)
        guard let rec = recs.first(where: { $0.hasService(from: [want]) }), let ch = rfcommChannel(rec) else {
            fail("No iAP2 UUID service in SDP (is the probe active?)")
        }
        id = ch
        log("iAP2 service found: RFCOMM channel \(ch)")
    }
    let del = Channel()
    var ch: IOBluetoothRFCOMMChannel?
    log("Opening RFCOMM channel \(id!)...")
    if !d.isConnected() {
        let c = d.openConnection()
        log(String(format: "openConnection 0x%08X, connected %@", c, d.isConnected() ? "yes" : "no"))
    }
    if d.isConnected() {
        let a = d.requestAuthentication()
        log(String(format: "requestAuthentication 0x%08X", a))
    }
    let r = d.openRFCOMMChannelSync(&ch, withChannelID: id!, delegate: del)
    log(String(format: "openRFCOMMChannelSync 0x%08X", r))
    if r != kIOReturnSuccess { fail("RFCOMM channel did not open") }
    if !del.opened { del.opened = true; del.openStatus = kIOReturnSuccess }
    guard del.opened, del.openStatus == kIOReturnSuccess, let c = ch else {
        fail(String(format: "RFCOMM not open (status 0x%08X)", del.openStatus))
    }
    let start = Date()
    var sent = 0
    for at in payload.isEmpty ? [] : [3.0, 10.0] {
        spin(at - Date().timeIntervalSince(start)) { del.closed }
        if del.closed { break }
        var buf = payload
        let w = buf.withUnsafeMutableBytes { c.writeSync($0.baseAddress, length: UInt16($0.count)) }
        sent += 1
        log("TX #\(sent) \(payload.count) bytes: \(hex(payload))  Status \(String(format: "0x%08X", w))")
    }
    spin(max(0, seconds - Date().timeIntervalSince(start))) { del.closed }
    if !del.closed {
        c.close()
        spin(3) { del.closed }
    }
    log("Finished: RX \(del.rxPackets) packets/\(del.rxBytes) bytes, TX \(sent)")
}

var args = Array(CommandLine.arguments.dropFirst())
func opt(_ name: String) -> String? {
    guard let i = args.firstIndex(of: name), i + 1 < args.count else { return nil }
    let v = args[i + 1]
    args.removeSubrange(i...(i + 1))
    return v
}
let logPath = opt("--log")
let channel = opt("--channel").flatMap { UInt8($0) }
let seconds = opt("--seconds").flatMap { Double($0) } ?? 60
let sendHex = opt("--send")
guard args.count == 2, ["info", "sdp", "connect"].contains(args[0]) else {
    print("Usage: spp_peer info|sdp|connect <address> [--channel N] [--seconds S] [--send HEX] [--log FILE]")
    exit(2)
}
if let p = logPath {
    let fd = open(p, O_CREAT | O_EXCL | O_WRONLY | O_NOFOLLOW, 0o600)
    if fd < 0 { fail("Cannot create a new private log at \(p)") }
    logFile = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
}
let payload = sendHex == "none" ? [] : sendHex.map { parseHex($0) ?? { fail("--send must be hex") }() } ?? Array("WCP-MAC-TEST\n".utf8)
let dev = device(args[1])
info(dev)
switch args[0] {
case "sdp": _ = sdp(dev)
case "connect": connect(dev, channel: channel, seconds: seconds, payload: payload)
default: break
}
