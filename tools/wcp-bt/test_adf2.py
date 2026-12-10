#!/usr/bin/env python3
"""Exercise the E0 L2 read probe against a local simulated module.

Use the exact user-supplied UGZZF image and a private adf2 build directory.
Simulator output may contain firmware bytes; this runner prints only case results.
"""

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def count(output, label):
    match = re.search(r"TEST " + re.escape(label) + r": (\d+) requests", output)
    return int(match.group(1)) if match else -1


def requests(output):
    return [(int(a, 16), int(n)) for a, n in
            re.findall(r"TEST request \d+ 0x([0-9a-f]+) (\d+)", output)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-image", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    args = parser.parse_args()
    if not args.module_image.is_file() or not (args.artifact_dir / "adf2_expected.h").is_file():
        parser.error("supply the exact image and a completed private adf2 build")
    failures = []

    def check(label, condition):
        print(("ok: " if condition else "FAIL: ") + label)
        if not condition:
            failures.append(label)

    with tempfile.TemporaryDirectory(prefix="adf2-host-") as temp_dir:
        exe = Path(temp_dir) / "adf2_host"
        subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-Wno-unused-function",
                        "-DWCP_HOSTTEST", "-I", str(HERE / "test"),
                        "-I", str(args.artifact_dir), str(HERE / "wcp_adf2.c"),
                        str(HERE / "test/adf2_host.c"), "-o", str(exe)], check=True)

        def run(scenario):
            result = subprocess.run([str(exe), str(args.module_image), scenario],
                                    capture_output=True, text=True)
            return result.returncode, result.stdout

        rc, output = run("normal")
        req = requests(output)
        check("normal exit", rc == 0 and "TEST ERROR" not in output)
        check("read command registered with both P0254 schemas",
              "RegisterCmd 0xadf0 kind=0 group=10 (4 address, 2 length)" in output and
              "RegisterCmd 0xadf0 kind=1 group=10 (17, 13 data)" in output)
        check("no request before AP start", count(output, "before 0xa503") == 0)
        check("25 first-round reads", count(output, "after round 1") == 25)
        check("no second round at 299 seconds", count(output, "after 299 s") == 25)
        check("21 second-round reads at 301 seconds", count(output, "after 301 s") == 46)
        check("no third round at 891 seconds", count(output, "after 891 s") == 46)
        check("21 third-round reads at 901 seconds", count(output, "after 901 s") == 67)
        check("no further reads after completion", count(output, "at end") == 67)
        check("all rounds complete", "finished in round 3 after 67 requests: all rounds complete" in output)
        check("cached dispatcher precedes uncached alias", req[:2] ==
              [(0x1c110178, 64), (0x3c110178, 64)])
        check("image comparisons for dispatcher, table, and handler",
              all(f"R1 #{i} address=0x{a:08x} length={n} match" in output
                  for i, a, n in ((1, 0x1c110178, 64), (2, 0x3c110178, 64),
                                  (3, 0x1c1243ec, 124), (4, 0x1c11d3d8, 64))))
        check("router table matches in later rounds",
              "R2 #3 address=0x1c1243ec length=124 match" in output and
              "R3 #3 address=0x1c1243ec length=124 match" in output)
        check("uniform code window logging", "R1 0x3c126000 all 256 bytes = 0x00" in output)
        check("nonuniform window logging", "R1 0x3c124c00+0c0 " in output)
        check("20 windows retained", output.count(" saved") == 20)
        check("windows stable in rounds two and three", output.count(" unchanged") == 40 and
              "round 2 complete, 0 windows changed" in output and
              "round 3 complete, 0 windows changed" in output)
        check("25 unique windows and 256-byte cap", len(set(req)) == 25 and
              all(n <= 256 for _, n in req))
        check("candidate and boot stack read via uncached alias",
              all(a >= 0x3c000000 for a, n in req if n == 256))

        rc, output = run("changed")
        check("one changed byte reported", rc == 0 and
              "R2 #12 address=0x3c126500 changed" in output and
              "R2 #12 1 byte(s) changed, first at +7" in output)
        check("probe continues after a changed window", count(output, "at end") == 67 and
              "round 3 complete, 1 windows changed" in output)

        rc, output = run("mirror")
        check("mirror mismatch stops after second read", count(output, "at end") == 2 and
              "finished in round 1 after 2 requests: image mismatch" in output)
        check("mirror mismatch location reported", "R1 #2 1 byte(s) differ, first at +5" in output)
        check("no candidate read after mirror mismatch",
              all(a != 0x3c124c00 for a, _ in requests(output)))

        rc, output = run("error")
        check("module error stops after third read", count(output, "at end") == 3 and
              "R1 #3 0xa0fe status=1 opcode=0xadf0" in output and
              "error reply 0xa0fe" in output)
        rc, output = run("timeout")
        check("observed timeout stops after fourth read", count(output, "at end") == 4 and
              "finished in round 1 after 4 requests: no reply within 10 s" in output)
        rc, output = run("length")
        check("bad reply length stops after sixth read", count(output, "at end") == 6 and
              "R1 #6 reply length 257 (field 255), expected 256" in output and
              "invalid reply length" in output)
        rc, output = run("early")
        check("no AP start means no reads", rc == 0 and
              count(output, "without 0xa503 after one hour") == 0 and
              "TEST ERROR" not in output)

    print(f"Overall: {28 - len(failures)}/28 checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
