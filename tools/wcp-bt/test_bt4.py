#!/usr/bin/env python3
"""Offline host checks for the Phase V4 outgoing SPP probe.

Uses synthetic peer addresses and a simulated HIF interface. Raw simulator
output stays inside this process; only pass/fail case names are printed.
"""

import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECT = "ff550200ee10"
SYN = "ff5a001d80240000e60101100007d000161e01010002020101030201d5"
A_BE, A_LE, B_BE = "112233445566", "665544332211", "112233445567"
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
    end = next((index for index in range(start, len(items)) if items[index].startswith("step ")), len(items))
    return items[start:end]


def conn(r1, function, address, instance=0):
    return f"connect r1=0x{r1:x} fn=0x{function:x} inst={instance} addr={address}"


def tx(data, instance=0):
    return f"tx op=0x6200 count=3 inst={instance} len={len(data) // 2} data={data}"


def main():
    check("synthetic detection has six bytes", len(DETECT) == 12)
    check("synthetic link SYN has 29 bytes", len(SYN) == 58)
    with tempfile.TemporaryDirectory(prefix="wcp-v4-host-") as temp_dir:
        exe = Path(temp_dir) / "bt4_host"
        subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-Wno-unused-function",
                        "-DWCP_MODE=1", "-DWCP_V2=1", "-DWCP_V3=1", "-DWCP_V4=1", "-DWCP_HOSTTEST",
                        "-I", str(HERE / "test"), str(HERE / "wcp_bt.c"),
                        str(HERE / "test/bt4_host.c"), "-o", str(exe)], check=True)
        ok, output = run(exe, "normal")
        item = events(output)
        check("normal: simulator completes", ok)
        check("normal: stock ConnectDevice runs before the SPP request",
              after(item, "connect") == [conn(0x400, 0x400, A_BE), conn(1, 1, A_BE)])
        check("normal: outgoing request is logged", "outgoing SPP request #1" in output)
        check("normal: no peer address in probe log",
              A_BE not in "\n".join(line for line in output.splitlines() if line.startswith("WCP_BT")))
        check("normal: SPP connection is attributed to the outgoing request",
              "SPP connected status=0x0 instance=0 after outgoing request" in output)
        check("normal: iAP2 detection is sent", after(item, "spp") == [tx(DETECT)])
        check("normal: no retry before 700 ms", after(item, "tick100") == [])
        check("normal: the next send is a link SYN", after(item, "tick700") == [tx(SYN)])
        check("normal: mixed disconnect removes SPP while connected",
              after(item, "disconnect23") == ["disconnect fn=0x22 inst=0"])
        check("normal: pure SPP disconnect passes through", after(item, "disconnect1") == ["disconnect fn=0x1 inst=0"])
        check("normal: received bytes are counted", "RX packets=1 length=4 total=4" in output)
        check("normal: retries stop after receive", after(item, "tick800") == [])
        check("normal: an active SPP link blocks another outgoing request",
              after(item, "connect2") == [conn(0x20, 0x20, A_BE)])
        check("normal: disconnect is observed", "SPP disconnected instance=0" in output)
        check("normal: mixed disconnect passes through after SPP ends",
              after(item, "disconnect23b") == ["disconnect fn=0x23 inst=0"])

        for scenario, expected_address, extra in (("le", A_LE, True),
                                                  ("masked_address", None, True),
                                                  ("foreign_peer", B_BE, False)):
            ok, output = run(exe, scenario)
            item = after(events(output), "connect")
            check(f"{scenario}: stock request runs first", ok and item and item[0].startswith("connect r1=0x6 fn=0x6"))
            address = expected_address or (item[0].split("addr=", 1)[1] if item else "")
            check(f"{scenario}: outgoing request matches peer condition",
                  item[1:] == ([conn(1, 1, address)] if extra else []))

        ok, output = run(exe, "spp_call")
        check("SPP stock calls are never duplicated", ok and after(events(output), "connect") == [conn(1, 1, A_BE)])
        for scenario in ("no_hfp", "hfp_error", "hfp_disconnected"):
            ok, output = run(exe, scenario)
            check(f"{scenario}: only the stock request is sent",
                  ok and after(events(output), "connect") == [conn(0x400, 0x400, A_BE)])
        ok, output = run(exe, "hfp_disconnected")
        check("hands-free disconnect clears eligibility", ok and "hands-free disconnected" in output)

        ok, output = run(exe, "limits")
        item = events(output)
        attempts = [index for index in range(8) if conn(1, 1, A_BE) in after(item, f"c{index}")]
        check("at most three outgoing requests at least 20 seconds apart", ok and attempts == [0, 2, 3])
        check("every bounded attempt retains the stock request",
              all(after(item, f"c{index}")[0] == conn(0x400, 0x400, A_BE) for index in range(8)))

        ok, output = run(exe, "spp_active")
        check("already-connected SPP blocks outgoing request", ok and
              after(events(output), "connect") == [conn(0x400, 0x400, A_BE)])
        ok, output = run(exe, "retry")
        sent = [event for event in events(output) if event.startswith("tx ")]
        check("retry sends exactly 20 alternating detection and SYN packets",
              ok and sent == [tx(DETECT if index % 2 == 0 else SYN, 1) for index in range(20)])
        ok, output = run(exe, "disconnect_idle")
        check("mixed disconnect is unchanged without SPP", ok and
              after(events(output), "disconnect") == ["disconnect fn=0x23 inst=0"])

    print("TOTAL", "ok" if not failures else f"{len(failures)} failures", f"({checks} checks)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
