#!/usr/bin/env python3
"""Offline host simulation of the Phase E3 one-boot router-entry probe.

The exact module image, private IE JSON, and generated header stay outside the
repository. Only pass/fail case names are printed; raw simulator output stays
inside this process. This does not execute code on the real radio module.
"""

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

import ieh

HERE = Path(__file__).resolve().parent
TARGET, ORIGINAL = 0x3C126000, 0x1C11D3D8
failures = []
checks = 0


def check(name, passed):
    global checks
    checks += 1
    print(("ok      " if passed else "FAIL    ") + name)
    if not passed:
        failures.append(name)


def run(exe, image, scenario):
    result = subprocess.run([str(exe), str(image), scenario], capture_output=True, text=True)
    output = result.stdout
    counts = re.search(r"TEST at end: (\d+) requests, (\d+) write commands, (\d+) entry writes", output)
    entry = re.search(r"TEST entry 0x([0-9a-f]{8})", output)
    finish = re.findall(r"WCP_BT: ADFE finished in round \d+ after [^\n]+", output)
    clean = result.returncode == 0 and "TEST FAIL" not in output and "WRONG" not in output
    return output, clean, tuple(map(int, counts.groups())) if counts else None, \
           int(entry.group(1), 16) if entry else None, finish


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-image", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--ie-config", type=Path, required=True)
    args = parser.parse_args()
    image, header_dir = args.module_image, args.artifact_dir
    if not image.is_file() or not (header_dir / "adfe_expected.h").is_file():
        parser.error("module image or private adfe_expected.h is missing")
    header = (header_dir / "adfe_expected.h").read_text(encoding="ascii")
    generated, _, layout = ieh.build(ieh.load_ie(args.ie_config))
    match = re.search(r"ADFE_CODE\[(\d+)\] = \{([^}]*)\}", header)
    embedded = bytes(int(x, 16) for x in re.findall(r"0x([0-9a-f]{2})", match.group(2))) if match else b""
    check("generated code matches the private build header", embedded == generated and len(generated) == 672)
    check("six counters start at the expected offset", layout["cnt"] - ieh.BASE == 0x23c and
          generated[0x23c:0x254] == bytes(24) and "#define ADFE_CNT_N 6u" in header)

    with tempfile.TemporaryDirectory(prefix="adfe-host-") as temp_dir:
        exe = Path(temp_dir) / "adfe_host"
        subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-Wno-unused-function", "-DWCP_HOSTTEST",
                        "-I", str(HERE / "test"), "-I", str(header_dir),
                        str(HERE / "wcp_adfe.c"), str(HERE / "test/adfe_host.c"), "-o", str(exe)], check=True)
        out, clean, counts, entry, finish = run(exe, image, "normal")
        check("normal: simulator and hook complete without an error", clean and "TEST hook n=8 0xa503: return destination, memcpy once and complete" in out)
        check("normal: read and write HIF schemas use P0254 types", all(x in out for x in (
              "RegisterCmd 0xadf0 kind=0 group=10 (4 address, 2 length)",
              "RegisterCmd 0xadf4 kind=0 group=10 (4 address, 4 value)",
              "RegisterCmd 0xadf4 kind=1 group=10 (2 status)")))
        check("normal: preparation finishes before AP start with 168 code writes",
              "TEST after round 1: 178 requests, 168 write commands" in out and
              "TEST before AP start: 178 requests" in out)
        check("normal: hook writes the entry exactly once before AP start",
              "AP start #1: queue entry before 0xa503" in out and "TEST entry 1 := 0x3c126000" in out)
        check("normal: six checks run at 0, 60, 300, 900, 1800, and 3600 seconds",
              all(f"TEST check {i} at {seconds} s:" in out for i, seconds in enumerate((0, 60, 300, 900, 1800, 3600), 1)))
        check("normal: counters rise and live table stays pointed at code",
              out.count("counters calls=") == 6 and "K6 counters calls=250 0318=10 extended=10" in out and
              out.count("entry points to code") == 6)
        check("normal: 203 requests, 169 writes, and no second entry", counts == (203, 169, 1) and
              entry == TARGET and len(finish) == 1 and "AP start #2" in out)
        check("normal: code and trailing bytes remain intact", "TEST code area matches code" in out and
              "TEST trailing bytes unchanged" in out and "TEST other table bytes matches image" in out)

        expected = {
            "ap_reply_first": ((203, 169, 1), TARGET, "entry set"),
            "second_ap": ((203, 169, 1), TARGET, "entry set"),
            "bad_hook": ((203, 169, 1), TARGET, "entry set"),
            "late_ap": ((178, 168, 0), ORIGINAL, "entry never sent"),
            "early_ap": ((0, 0, 0), ORIGINAL, "entry never sent"),
            "table_initial": ((3, 0, 0), None, "entry never sent"),
            "status": ((56, 50, 0), ORIGINAL, "entry never sent"),
            "error": ((179, 169, 1), ORIGINAL, "entry sent without confirmation"),
            "entry_timeout": ((179, 169, 1), TARGET, "entry sent without confirmation"),
            "entry_status": ((179, 169, 1), ORIGINAL, "entry sent without confirmation"),
            "ap_no_reply": ((187, 169, 1), TARGET, None),
            "code_change": ((187, 170, 2), ORIGINAL, "entry restored"),
            "counter_change": ((193, 170, 2), ORIGINAL, "entry restored"),
            "inconsistent": ((193, 170, 2), ORIGINAL, "entry restored"),
            "table_change": ((186, 170, 2), ORIGINAL, "entry restored"),
            "live_timeout": ((184, 169, 1), TARGET, "entry set"),
            "restore_status": ((186, 170, 2), TARGET, "entry restore without confirmation"),
        }
        for scenario, (wanted_counts, wanted_entry, wanted_state) in expected.items():
            out, clean, counts, entry, finish = run(exe, image, scenario)
            check(f"{scenario}: bounded requests and expected entry state",
                  clean and counts == wanted_counts and (wanted_entry is None or entry == wanted_entry) and
                  (wanted_state is None or (len(finish) == 1 and wanted_state in finish[0])))

        out, clean, counts, entry, finish = run(exe, image, "ap_reply_first")
        check("early AP reply starts checks after entry confirmation", clean and
              "TEST after entry: 183 requests" in out)
        out, clean, counts, entry, finish = run(exe, image, "second_ap")
        check("second AP start does not queue another entry", clean and "AP start #2, state 5: no entry" in out)
        out, clean, counts, entry, finish = run(exe, image, "bad_hook")
        check("foreign hook calls copy without entry side effects", clean and
              out.count("hook: unexpected call") == 2)
        out, clean, counts, entry, finish = run(exe, image, "ap_no_reply")
        check("missing AP reply triggers delayed checks", clean and
              "no 0xa503 reply within 60 s after entry; checking begins" in out)
        out, clean, counts, entry, finish = run(exe, image, "code_change")
        check("changed code requests stock entry restoration", clean and
              "TEST entry 2 := 0x1c11d3d8" in out)

    print("TOTAL", "ok" if not failures else f"{len(failures)} failures", f"({checks} checks)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
