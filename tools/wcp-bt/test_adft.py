#!/usr/bin/env python3
"""Exercise the read-only O8 module-clock probe against a local simulator.

Requires an exact user-supplied UGZZF image and a private adft build output.
The simulator's raw output can contain image bytes; this runner prints only
case results.
"""

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def times(output):
    return [(int(high, 16), int(low), int(wa_ms)) for high, low, wa_ms in
            re.findall(r"systim=0x([0-9a-f]{4})[0-9a-f]{8} low=(\d+) wa_ms=(\d+)", output)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-image", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    args = parser.parse_args()
    if not args.module_image.is_file() or not (args.artifact_dir / "adft_expected.h").is_file():
        parser.error("supply the exact image and a completed private adft build")
    failures = []
    checks = 0

    def check(label, condition):
        nonlocal checks
        checks += 1
        print(("ok: " if condition else "FAIL: ") + label)
        if not condition:
            failures.append(label)

    with tempfile.TemporaryDirectory(prefix="adft-host-") as temp_dir:
        exe = Path(temp_dir) / "adft_host"
        subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-Wno-unused-function",
                        "-DWCP_HOSTTEST", "-I", str(HERE / "test"),
                        "-I", str(args.artifact_dir), str(HERE / "wcp_adft.c"),
                        str(HERE / "test/adft_host.c"), "-o", str(exe)], check=True)

        def run(scenario):
            result = subprocess.run([str(exe), str(args.module_image), scenario],
                                    capture_output=True, text=True)
            return result.returncode, result.stdout

        def stops(scenario, requests, reason):
            rc, output = run(scenario)
            check(f"{scenario}: stops after {requests} requests",
                  rc == 0 and "TEST ERROR" not in output and reason in output and
                  f"after {requests} requests: {reason}" in output and
                  f"TEST at end: {requests} requests" in output)

        rc, output = run("normal")
        check("normal exit", rc == 0 and "TEST ERROR" not in output)
        check("only adf0 registered with P0254 schemas",
              "RegisterCmd 0xadf0 kind=0 group=10 (4 address, 2 length)" in output and
              "RegisterCmd 0xadf0 kind=1 group=10 (17, 13 data)" in output and
              "RegisterCmd 0xadf4" not in output)
        check("no request before AP start", "TEST before 0xa503: 0 requests" in output)
        check("AP start reports WA elapsed time", "ADFT saw 0xa503, wa_ms=25000" in output)
        first = re.findall(r"TEST request \d+ 0x([0-9a-f]+)", output)[:3]
        check("round one has dispatcher and two time reads",
              "TEST after round 1: 3 requests" in output and
              first == ["1c110178", "1c04feb8", "1c04feb8"])
        check("dispatcher matches image",
              "#1 address=0x1c110178 length=64 matched image" in output)
        samples = times(output)
        check("four SYSTIM samples with WA elapsed time", len(samples) == 4)
        check("first clock sample starts near WA registration",
              samples[:1] == [(0, 28040, 25040)])
        deltas = [(int(ticks), int(ms), int(same)) for ticks, ms, same in
                  re.findall(r"since prior read: ticks=(\d+) ms=(\d+) high_same=(\d)", output)]
        check("sample deltas follow millisecond tick", len(deltas) == 3 and
              all(ticks == ms and same == 1 for ticks, ms, same in deltas))
        check("full 32-byte time block logged four times",
              output.count("0x1c04feb8+000 ") == 4)
        check("no second round at 299 seconds", "TEST after 299 s: 3 requests" in output)
        check("second round at 301 seconds", "TEST after 301 s: 4 requests" in output)
        check("no third round at 899 seconds", "TEST after 899 s: 4 requests" in output)
        check("third round and completion at 901 seconds",
              "TEST after 901 s: 5 requests" in output and
              "finished in round 3 after 5 requests: all reads complete" in output)
        check("no later requests", "TEST at end: 5 requests, 4 time reads" in output)

        rc, output = run("old")
        samples = times(output)
        check("high word carries uptime beyond 2^32 milliseconds",
              rc == 0 and len(samples) == 4 and
              all(high == 1 for high, _, _ in samples) and
              samples[0][1] == (4400000000 + 25040) - (1 << 32))

        stops("dispatcher", 1, "mismatch")
        stops("error", 3, "error reply 0xa0fe")
        stops("timeout", 2, "no reply within 10 s")
        stops("length", 2, "invalid reply length")

        rc, output = run("early")
        check("without AP start no request is sent", rc == 0 and
              "TEST without 0xa503 after one hour: 0 requests" in output and
              "TEST ERROR" not in output)

    print(f"Overall: {checks - len(failures)}/{checks} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
