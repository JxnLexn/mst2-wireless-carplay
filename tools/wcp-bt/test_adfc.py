"""Offline host simulation of the E2 write-and-readback probe.

Requires the exact module image and a private build artifact directory.
Checks sequencing, bounded writes, readback, timing, and stop-on-error behavior.
"""
import argparse
import re
import ieh
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

fails = []


def case(name, cond):
    print(("ok      " if cond else "FAIL  ") + name)
    if not cond:
        fails.append(name)


def build(tmp, expected):
    exe = tmp / "adfc_host"
    subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-Wno-unused-function", "-DWCP_HOSTTEST",
                    "-I", str(HERE / "test"), "-I", str(expected),
                    str(HERE / "wcp_adfc.c"), str(HERE / "test/adfc_host.c"), "-o", str(exe)], check=True)
    return exe


def run(exe, image, scenario):
    r = subprocess.run([str(exe), str(image), scenario], capture_output=True, text=True)
    return r.returncode, r.stdout


def stops(exe, image, scenario, reqs, writes, why, extra=""):
    rc, out = run(exe, image, scenario)
    case(f"{scenario}: stop after {reqs} requests and {writes} write commands ({why}), no further requests{extra}",
         rc == 0 and "TEST FAIL" not in out and f"after {reqs} requests ({writes} write commands): {why}" in out
         and f"TEST at end: {reqs} requests, {writes} write commands" in out)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-image", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--ie-config", type=Path, required=True)
    args = parser.parse_args()
    image, expected = args.module_image, args.artifact_dir
    if not image.is_file() or not (expected / "adfc_expected.h").is_file():
        parser.error("module image or private adfc_expected.h is missing")
    hdr = (expected / "adfc_expected.h").read_text()
    code, _, _ = ieh.build(ieh.load_ie(args.ie_config))
    m = re.search(r"ADFC_CODE\[(\d+)\] = \{([^}]*)\}", hdr)
    case("adfc_expected.h contains exactly the generated pre-handler", m and bytes(int(x, 16) for x in m.group(2).split(",")) == code)
    words = len(code) // 4
    with tempfile.TemporaryDirectory(prefix="adfc-host-") as temp_dir:
        exe = build(Path(temp_dir), expected)

        rc, out = run(exe, image, "normal")
        case("normal: exit 0, no test errors", rc == 0 and "TEST FAIL" not in out)
        case("normal: 0xadf0 and 0xadf4 registered, group 10, P0254 schemas",
             "RegisterCmd 0xadf0 kind=0 group=10 (4 address, 2 length)" in out
             and "RegisterCmd 0xadf4 kind=0 group=10 (4 address, 4 value)" in out
             and "RegisterCmd 0xadf4 kind=1 group=10 (2 status)" in out)
        case("normal: no request before 0xa503", "TEST before 0xa503: 0 requests" in out)
        reads = re.findall(r"TEST request \d+ 0x([0-9a-f]+) (\d+)", out)
        first = [a for a, _ in reads[:6]]
        case("normal: cached dispatcher, mirror, jump table, then three windows at 0x3c126000",
             first == ["1c110178", "3c110178", "1c1243ec", "3c126000", "3c126100", "3c126200"])
        r1 = 6 + words + 4
        case(f"normal: round 1 with {r1} requests, including {words} write commands",
             f"TEST after round 1: {r1} requests, {words} write commands" in out)
        case("normal: three readback windows match code and trailing baseline",
             out.count("code matches, trailing bytes unchanged") == 6)
        case("normal: jump table matches the image before and after writes",
             out.count("address=0x1c1243ec length=124 as expected") == 3)
        case("normal: no round 2 after 299 s", f"TEST after 299 s: {r1} requests" in out)
        case("normal: round 2 complete after 301 s", f"TEST after 301 s: {r1 + 4} requests" in out
             and f"finished in round 2 after {r1 + 4} requests ({words} write commands): all steps as expected" in out)
        case("normal: no further requests", f"TEST at end: {r1 + 4} requests, {words} write commands" in out)
        case("normal: code area matches code, trailing bytes unchanged",
             "TEST code area matches code" in out and "TEST trailing bytes unchanged" in out)
        case("normal: progress logs first and last word address",
             f"{words} of {words} words written" in out and "write word 0 address=0x3c126000" in out
             and f"write word {words - 1} address=0x{0x3c126000 + 4 * (words - 1):08x}" in out)

        rc, out = run(exe, image, "existing")
        case("existing: code already in RAM, still written and verified",
             rc == 0 and "TEST FAIL" not in out and "256 bytes already match code" in out
             and f"{len(code) - 512} bytes already match code" in out and "all steps as expected" in out)

        out = stops(exe, image, "mirror", 2, 0, "mismatch", ", no write")
        out = stops(exe, image, "table_initial", 3, 0, "mismatch", ", no write when jump table differs")
        stops(exe, image, "status", 6 + 50, 50, "nonzero status")
        stops(exe, image, "error", 6 + 10, 10, "error reply 0xa0fe")
        stops(exe, image, "timeout", 6 + 100, 100, "no reply within 10 s")
        stops(exe, image, "length", 6 + 5, 5, "invalid reply length")
        out = stops(exe, image, "ineffective", 6 + words + 2, words, "mismatch", ", readback catches ineffective write")
        case("ineffective: first mismatch in second window at +52 (word 77)", "first at +52" in out)
        out = stops(exe, image, "side_effect", 6 + words + 3, words, "mismatch", ", side effect after code is detected")
        stops(exe, image, "table", 6 + words + 4, words, "mismatch", ", jump table changed after writing")
        stops(exe, image, "round2", r1 + 1, words, "mismatch", ", change between rounds")

        rc, out = run(exe, image, "early")
        case("early: without 0xa503 no request even after one hour",
             "TEST without 0xa503 after one hour: 0 requests" in out and "TEST FAIL" not in out)

        print("TOTAL", "ok" if not fails else f"{len(fails)} failures")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
