#!/usr/bin/env python3
"""Build a volatile SH-2A HipReq pre-handler from a private IE configuration.

The caller supplies the six-byte Bluetooth address and display strings in a
private JSON file. The generated code and IE contain device-specific data and
must be written outside this repository. E2 writes and reads this code in RAM
without changing the dispatch table; execution was tested separately in E3.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sh2a import Asm  # noqa: E402

BASE = 0x3c126000      # uncached alias of the candidate RAM window
ORIG = 0x1c11d3d8      # original HipReq handler
ALLOC = 0x1c10ffbc     # heap allocation: size in r4, pointer or zero in r0
FREE = 0x1c1100b0      # heap free: pointer in r4 (zero accepted)
MAX_LEN = 1024
MIN_LEN = 36           # 24-byte 802.11 header and 12-byte fixed fields
MAGIC = 0x57435049     # "WCPI"
VERSION = 1
COUNTERS = ("calls", "signal_0318", "extended", "already_has_ie", "allocation_failed", "rejected")
# class 0x0401 message: length u16 and pointer u32 for each part
MSG_SIG_LEN, MSG_SIG_PTR = 12, 16
SLOTS = ({"name": "data1", "len": 20, "ptr": 24, "sig": 8, "fc": 0x80},   # Beacon
         {"name": "data2", "len": 28, "ptr": 32, "sig": 12, "fc": 0x50})  # Probe Response

def apple_ie(addr6, name, manufacturer, model):
    """Construct the 71-byte reference-layout Apple IE from caller-supplied fields."""
    if len(addr6) != 6 or not all(isinstance(value, bytes) and value for value in
                                   (name, manufacturer, model)):
        raise ValueError("address and nonempty byte strings are required")
    tlv = [(0x00, b"\x00\x22"), (0x01, name), (0x02, manufacturer), (0x03, model),
           (0x04, b"\x00\x01\xa9"), (0x06, addr6), (0x07, addr6),
           (0xdd, b"\x00\xa0\x40\x00")]
    if any(len(value) > 255 for _, value in tlv):
        raise ValueError("a TLV field exceeds 255 bytes")
    body = b"\x00\xa0\x40\x00" + b"".join(bytes([kind, len(value)]) + value for kind, value in tlv)
    ie = bytes([0xdd, len(body)]) + body
    if len(ie) != 71:
        raise ValueError("this E2 build requires a 71-byte IE")
    return ie


def load_ie(config_path):
    """Read private JSON without logging its contents or device identifier."""
    values = json.loads(Path(config_path).read_text(encoding="utf-8"))
    address = values["bluetooth_address"].replace(":", "")
    if len(address) != 12:
        raise ValueError("bluetooth_address must have six bytes")
    addr6 = bytes.fromhex(address)
    return apple_ie(addr6, values["name"].encode("ascii"),
                    values["manufacturer"].encode("ascii"), values["model"].encode("ascii"))


def build(ie):
    ielen = len(ie)
    assert 0 < ielen <= 127
    a = Asm(BASE)

    def inc(k):
        a.mova("cnt")
        a.movl_ld_disp(4 * k, "r0", "r1")
        a.addi(1, "r1")
        a.movl_st_disp("r1", 4 * k, "r0")

    def jump_if_true(label):   # long branch when T = 1
        skip = f"_s{len(a.items)}"
        a.bf(skip)
        a.bra(label)
        a.nop()
        a.label(skip)

    def jump_if_false(label):  # long branch when T = 0
        skip = f"_s{len(a.items)}"
        a.bt(skip)
        a.bra(label)
        a.nop()
        a.label(skip)

    a.label("entry")
    for r in ("r8", "r9", "r10", "r11", "r12", "r13", "r14"):
        a.movl_push(r, "r15")
    a.stsl_pr("r15")
    a.mov("r4", "r14")
    inc(0)
    a.movl_ld("r14", "r13")                 # message
    a.tst("r13", "r13")
    jump_if_true("out")
    a.movw_ld_disp(MSG_SIG_LEN, "r13")
    a.extuw("r0", "r0")
    a.movi(14, "r1")
    a.cmphs("r1", "r0")                     # signal length >= 14
    jump_if_false("out")
    a.movl_ld_disp(MSG_SIG_PTR, "r13", "r11")
    a.tst("r11", "r11")
    jump_if_true("out")
    a.movb_ld("r11", "r0")
    a.cmpeq_r0(0x18)                        # signal 0x0318, little-endian
    jump_if_false("out")
    a.movb_ld_disp(1, "r11")
    a.cmpeq_r0(0x03)
    jump_if_false("out")
    inc(1)

    for s in SLOTS:
        p = s["name"]
        fc = s["fc"] - 0x100 if s["fc"] & 0x80 else s["fc"]   # mov.b sign extends
        a.movw_ld_disp(s["len"], "r13")
        a.extuw("r0", "r10")                # length
        a.tst("r10", "r10")
        jump_if_true(p + "_done")           # empty part: no action or counter
        a.movl_ld_disp(s["ptr"], "r13", "r9")
        a.tst("r9", "r9")
        jump_if_true(p + "_reject")
        a.movi(MIN_LEN, "r1")
        a.cmphs("r1", "r10")                # length >= MIN_LEN
        jump_if_false(p + "_reject")
        a.movw_pc("max_len", "r1")
        a.cmphs("r10", "r1")                # MAX_LEN >= length
        jump_if_false(p + "_reject")
        a.movb_ld("r9", "r0")
        a.cmpeq_r0(fc)                      # frame control
        jump_if_false(p + "_reject")
        a.movb_ld_disp(s["sig"], "r11")     # DATAREF length in signal, little-endian
        a.extub("r0", "r2")
        a.movb_ld_disp(s["sig"] + 1, "r11")
        a.extub("r0", "r0")
        a.shll8("r0")
        a.or_("r2", "r0")
        a.cmpeq("r10", "r0")
        jump_if_false(p + "_reject")
        # detect an existing IE suffix
        a.movi(ielen, "r3")
        a.cmphs("r3", "r10")
        jump_if_false(p + "_nodup")
        a.mov("r9", "r1")
        a.add("r10", "r1")
        a.addi(-ielen, "r1")
        a.mova("ie")
        a.mov("r0", "r2")
        a.label(p + "_dl")
        a.movb_inc("r1", "r0")
        a.movb_inc("r2", "r7")
        a.cmpeq("r0", "r7")
        a.bf(p + "_nodup")
        a.dt("r3")
        a.bf(p + "_dl")
        inc(3)
        a.bra(p + "_done")
        a.nop()
        a.label(p + "_nodup")
        a.mov("r10", "r4")
        a.addi(ielen, "r4")
        a.movl_pc("l_alloc", "r0")
        a.jsr("r0")
        a.nop()
        a.tst("r0", "r0")
        a.bf(p + "_ok")
        inc(4)
        a.bra(p + "_done")
        a.nop()
        a.label(p + "_ok")
        a.mov("r0", "r8")                   # new buffer
        a.mov("r9", "r1")
        a.mov("r8", "r2")
        a.mov("r10", "r3")
        a.label(p + "_cl")
        a.movb_inc("r1", "r0")
        a.movb_st("r0", "r2")
        a.addi(1, "r2")
        a.dt("r3")
        a.bf(p + "_cl")
        a.mova("ie")
        a.mov("r0", "r1")
        a.movi(ielen, "r3")
        a.label(p + "_il")
        a.movb_inc("r1", "r0")
        a.movb_st("r0", "r2")
        a.addi(1, "r2")
        a.dt("r3")
        a.bf(p + "_il")
        a.mov("r10", "r0")
        a.addi(ielen, "r0")
        a.movw_st_disp(s["len"], "r13")     # message length
        a.movb_st_disp(s["sig"], "r11")     # DATAREF length in signal, little-endian
        a.shlr8("r0")
        a.movb_st_disp(s["sig"] + 1, "r11")
        a.movl_st_disp("r8", s["ptr"], "r13")  # message pointer
        a.mov("r9", "r4")
        a.movl_pc("l_free", "r0")
        a.jsr("r0")                         # free old buffer
        a.nop()
        inc(2)
        a.bra(p + "_done")
        a.nop()
        a.label(p + "_reject")
        inc(5)
        a.label(p + "_done")

    a.label("out")
    a.mov("r14", "r4")
    a.ldsl_pr("r15")
    for r in ("r14", "r13", "r12", "r11", "r10", "r9", "r8"):
        a.movl_inc("r15", r)
    a.movl_pc("l_orig", "r0")
    a.jmp("r0")
    a.nop()

    a.align4()
    a.label("l_orig")
    a.long(ORIG)
    a.label("l_alloc")
    a.long(ALLOC)
    a.label("l_free")
    a.long(FREE)
    a.label("max_len")
    a.word(MAX_LEN)
    a.align4()
    a.label("magic")
    a.long(MAGIC)
    a.long(VERSION)
    a.label("cnt")
    for _ in COUNTERS:
        a.long(0)
    a.label("ie")
    a.bytes(ie)
    a.align4()
    while (a._here() - BASE) % 4:
        a.bytes(b"\0")
    blob, listing = a.assemble()
    assert len(blob) % 4 == 0
    layout = {k: a.labels[k] for k in ("entry", "out", "l_orig", "l_alloc", "l_free", "magic", "cnt", "ie")}
    return blob, listing, layout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True,
                        help="private JSON with bluetooth_address, name, manufacturer, model")
    parser.add_argument("--output", type=Path, required=True,
                        help="new private output directory outside this repository")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    output = args.output.expanduser().resolve()
    if output == root or root in output.parents or output.exists():
        parser.error("--output must be a new directory outside this repository")
    try:
        ie = load_ie(args.config)
        blob, listing, layout = build(ie)
        os.umask(0o077)
        output.mkdir(mode=0o700, parents=True)
        (output / "ieh.bin").write_bytes(blob)
        (output / "ieh.lst").write_text("\n".join(f"{pc:08x}  {text}" for pc, text in listing) + "\n")
        record = {"base": hex(BASE), "length": len(blob), "sha256": hashlib.sha256(blob).hexdigest(),
                  "instructions": len(listing), "labels": {key: hex(value) for key, value in layout.items()},
                  "counters": list(COUNTERS), "ie_length": len(ie),
                  "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        (output / "ieh.json").write_text(json.dumps(record, indent=2) + "\n", encoding="ascii")
        print(f"ieh: {len(blob)} bytes, {len(listing)} instructions, SHA-256 {record['sha256']}")
    except (OSError, KeyError, ValueError, UnicodeError) as error:
        parser.exit(1, f"IE build failed: {error}\n")


if __name__ == "__main__":
    main()
