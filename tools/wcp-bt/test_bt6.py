#!/usr/bin/env python3
"""Synthetic host checks for the Phase V6 Bluetooth iAP2 link handshake."""

import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECT = "ff550200ee10"
SYN = "ff5a001d80240000e60101100007d000161e01010002020101030201d5"
ACK = "ff5a00094024c0007a"
checks = 0
failures = []


def check(name, passed):
    global checks
    checks += 1
    print(("ok      " if passed else "FAIL    ") + name)
    if not passed:
        failures.append(name)


def run(exe, scenario):
    result = subprocess.run([str(exe), scenario], capture_output=True, text=True)
    return result.returncode == 0 and "TEST FAIL" not in result.stdout and \
           "TEST complete" in result.stdout, result.stdout


def events(output):
    return [line[3:] for line in output.splitlines() if line.startswith("EV ")]


def after(items, step):
    start = items.index("step " + step) + 1
    end = next((index for index in range(start, len(items))
                if items[index].startswith("step ")), len(items))
    return items[start:end]


def tx(data):
    return f"tx op=0x6200 count=3 inst=0 len={len(data) // 2} data={data}"


def main():
    check("SYN length and checksums", len(bytes.fromhex(SYN)) == 29 and
          sum(bytes.fromhex(SYN)[:9]) % 256 == 0 and
          sum(bytes.fromhex(SYN)[9:]) % 256 == 0)
    check("ACK length and checksum", len(bytes.fromhex(ACK)) == 9 and
          sum(bytes.fromhex(ACK)) % 256 == 0)
    with tempfile.TemporaryDirectory(prefix="wcp-v6-host-") as temp_dir:
        exe = Path(temp_dir) / "bt6_host"
        subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-Wno-unused-function",
                        "-DWCP_MODE=1", "-DWCP_V2=1", "-DWCP_V3=1", "-DWCP_V4=1",
                        "-DWCP_V5=1", "-DWCP_V6=1", "-DWCP_HOSTTEST",
                        "-I", str(HERE / "test"), str(HERE / "wcp_bt.c"),
                        str(HERE / "test/bt4_host.c"), "-o", str(exe)], check=True)

        ok, output = run(exe, "v6_link")
        item = events(output)
        check("valid exchange completes without callback sends", ok)
        check("message request is substituted once",
              after(item, "connect") == ["connect r1=0x1 fn=0x1 inst=0 addr=112233445566"])
        check("SPP sends detection", after(item, "spp") == [tx(DETECT)])
        check("detection answer leads to SYN", after(item, "detection") == [tx(SYN)])
        check("SYN+ACK leads to ACK with peer PSN", after(item, "synack") == [tx(ACK)])
        check("StartIdentification remains observable",
              "RX packets=3 length=16 total=51 data=ff5a0010404e2401e4404000061d005d" in output)
        check("control packet gets no fabricated reply", after(item, "control") == [])
        check("duplicate SYN+ACK gets no second ACK", after(item, "duplicate_synack") == [])
        check("linked state sends no timed repeat", after(item, "after_link") == [])
        check("stage transition is logged", "queue link SYN" in output and
              "queue link ACK" in output)

        ok, output = run(exe, "v6_invalid")
        item = events(output)
        check("invalid-input scenario completes", ok)
        for stage in ("early", "short_detection", "bad_checksum", "wrong_pan",
                      "ack_only", "wrong_length", "short_header"):
            check(f"{stage} produces no handshake packet", after(item, stage) == [])
        check("valid detection still starts SYN", after(item, "detection") == [tx(SYN)])
        check("valid SYN+ACK still starts ACK", after(item, "synack") == [tx(ACK)])

        ok, output = run(exe, "v6_retry")
        item = events(output)
        check("retry scenario completes", ok)
        check("detection waits 700 ms", after(item, "before_detect_retry") == [] and
              after(item, "detect_retry") == [tx(DETECT)])
        check("SYN waits 2000 ms", after(item, "before_syn_retry") == [] and
              after(item, "syn_retry") == [tx(SYN)])
        check("ACK ends retries", after(item, "after_link") == [])

        ok, output = run(exe, "v6_cap")
        sent = [event for event in events(output) if event.startswith("tx ")]
        check("packet budget remains 20 per SPP session",
              ok and sent == [tx(DETECT)] + [tx(SYN)] * 19)
        ok, output = run(exe, "v6_teardown")
        item = events(output)
        check("teardown stops pending link sends", ok and
              after(item, "after_disconnect") == [])
        check("next SPP session begins with detection", after(item, "reconnect") == [tx(DETECT)])

    print("TOTAL", "ok" if not failures else f"{len(failures)} failures", f"({checks} checks)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
