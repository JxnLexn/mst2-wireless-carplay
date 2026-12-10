#!/usr/bin/env python3
"""Exercise the bounded E1 write probe against a local simulated module.

Requires the exact user-supplied UGZZF image and a private adfw build output.
The simulator's raw output can contain image bytes; this runner prints only
case results.
"""

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET, PATTERN_A, PATTERN_B = 0x3c126000, 0xc35a3ca5, 0x3ca5c35a


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-image", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    args = parser.parse_args()
    if not args.module_image.is_file() or not (args.artifact_dir / "adfw_expected.h").is_file():
        parser.error("supply the exact image and a completed private adfw build")
    failures = []
    checks = 0

    def check(label, condition):
        nonlocal checks
        checks += 1
        print(("ok: " if condition else "FAIL: ") + label)
        if not condition:
            failures.append(label)

    with tempfile.TemporaryDirectory(prefix="adfw-host-") as temp_dir:
        exe = Path(temp_dir) / "adfw_host"
        subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-Wno-unused-function",
                        "-DWCP_HOSTTEST", "-I", str(HERE / "test"),
                        "-I", str(args.artifact_dir), str(HERE / "wcp_adfw.c"),
                        str(HERE / "test/adfw_host.c"), "-o", str(exe)], check=True)

        def run(scenario):
            result = subprocess.run([str(exe), str(args.module_image), scenario],
                                    capture_output=True, text=True)
            output = result.stdout
            match = re.search(r"TEST at end: (\d+) requests, (\d+) writes", output)
            end = (int(match.group(1)), int(match.group(2))) if match else (-1, -1)
            writes = [(int(a, 16), int(v, 16)) for a, v in
                      re.findall(r"TEST write \d+ 0x([0-9a-f]+) 0x([0-9a-f]+)", output)]
            return result.returncode, output, end, writes

        def stops(scenario, requests, writes, reason, extras=()):
            rc, output, end, _ = run(scenario)
            check(f"{scenario}: stops after {requests} requests and {writes} writes",
                  rc == 0 and "TEST ERROR" not in output and end == (requests, writes) and
                  reason in output and
                  f"after {requests} requests ({writes} writes)" in output)
            for excerpt in extras:
                check(f"{scenario}: expected diagnostic", excerpt in output)
            return output

        rc, output, end, writes = run("normal")
        match = re.search(r"#3 address=0x3c126000 saved, word0=0x([0-9a-f]+)", output)
        old = int(match.group(1), 16) if match else -1
        check("normal exit", rc == 0 and "TEST ERROR" not in output)
        check("read and write schemas registered",
              all(value in output for value in (
                  "RegisterCmd 0xadf0 kind=0 group=10 (4 address, 2 length)",
                  "RegisterCmd 0xadf0 kind=1 group=10 (17, 13 data)",
                  "RegisterCmd 0xadf4 kind=0 group=10 (4 address, 4 value)",
                  "RegisterCmd 0xadf4 kind=1 group=10 (2 status)")))
        check("no request before AP start", "TEST before 0xa503: 0 requests" in output)
        check("round one has ten requests and three writes",
              "TEST after round 1: 10 requests, 3 writes" in output)
        check("only target gets pattern A, pattern B, and old word",
              writes == [(TARGET, PATTERN_A), (TARGET, PATTERN_B), (TARGET, old)])
        actions = re.findall(r"TEST (?:read|write) \d+ 0x([0-9a-f]+)", output)
        check("baseline reads precede first write", actions[:4] ==
              ["1c110178", "3c110178", "3c126000", "3c126000"] and
              output.index("TEST read 3 ") < output.index("TEST write 4 "))
        check("full-window readbacks match", output.count("matched") >= 7)
        check("round two does not start at 299 seconds", "TEST after 299 s: 10 requests" in output)
        check("round two adds two reads at 301 seconds", "TEST after 301 s: 12 requests" in output)
        check("normal finish has 12 requests and only three writes", end == (12, 3) and
              "finished in round 2 after 12 requests (3 writes): all steps matched" in output)
        check("RAM restored", "TEST RAM restored" in output)

        stops("ineffective", 5, 1, "mismatch",
              ("#5 address=0x3c126000 length=256 word0=", "different"))
        stops("byteorder", 5, 1, "mismatch",
              ("word0=0xa53c5ac3 different", "4 byte(s) differ, first at +0"))
        stops("sideeffect", 5, 1, "mismatch", ("1 byte(s) differ, first at +100",))
        stops("status", 4, 1, "nonzero status", ("0xadf4 status=1",))
        stops("error", 4, 1, "error reply 0xa0fe", ("0xa0fe status=1 opcode=0xadf4",))
        stops("timeout", 4, 1, "no reply within 10 s")
        stops("length", 4, 1, "invalid reply length",
              ("0xadf4 reply length 4, expected 2",))
        stops("mirror", 2, 0, "mismatch")
        stops("pattern", 3, 0, "old word equals a test pattern")
        output = stops("table", 10, 3, "mismatch",
                       ("#10 address=0x1c1243ec length=124",))
        check("table mismatch occurs after RAM restoration", "TEST RAM restored" in output)

        rc, output, _, _ = run("early")
        check("without AP start no request is sent", rc == 0 and
              "TEST without 0xa503 after one hour: 0 requests" in output and
              "TEST ERROR" not in output)

    print(f"Overall: {checks - len(failures)}/{checks} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
