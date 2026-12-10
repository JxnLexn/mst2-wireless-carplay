#!/usr/bin/env python3
"""Offline host checks for the Phase V5 message-to-SPP substitution.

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
    with tempfile.TemporaryDirectory(prefix="wcp-v5-host-") as temp_dir:
        exe = Path(temp_dir) / "bt5_host"
        subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-Wno-unused-function",
                        "-DWCP_MODE=1", "-DWCP_V2=1", "-DWCP_V3=1", "-DWCP_V4=1",
                        "-DWCP_V5=1", "-DWCP_HOSTTEST", "-I", str(HERE / "test"),
                        str(HERE / "wcp_bt.c"), str(HERE / "test/bt4_host.c"),
                        "-o", str(exe)], check=True)

        ok, output = run(exe, "normal")
        item = events(output)
        check("normal: simulator completes", ok)
        check("normal: message request becomes exactly one SPP call",
              after(item, "connect") == [conn(1, 1, A_BE)])
        check("normal: substitution is logged", "outgoing SPP replaces message request #1" in output)
        check("normal: no peer address in probe log",
              A_BE not in "\n".join(line for line in output.splitlines() if line.startswith("WCP_BT")))
        check("normal: SPP connection follows outgoing request",
              "SPP connected status=0x0 instance=0 after outgoing request" in output)
        check("normal: detection is sent", after(item, "spp") == [tx(DETECT)])
        check("normal: no retry before 700 ms", after(item, "tick100") == [])
        check("normal: next send is link SYN", after(item, "tick700") == [tx(SYN)])
        check("normal: mixed disconnect removes SPP while connected",
              after(item, "disconnect23") == ["disconnect fn=0x22 inst=0"])
        check("normal: pure SPP disconnect passes through",
              after(item, "disconnect1") == ["disconnect fn=0x1 inst=0"])
        check("normal: received bytes are counted", "RX packets=1 length=4 total=4" in output)
        check("normal: retries stop after receive", after(item, "tick800") == [])
        check("normal: unrelated later phonebook request passes through",
              after(item, "connect2") == [conn(0x20, 0x20, A_BE)])
        check("normal: disconnect is observed", "SPP disconnected instance=0" in output)
        check("normal: mixed disconnect passes through after SPP ends",
              after(item, "disconnect23b") == ["disconnect fn=0x23 inst=0"])

        for scenario, address, substituted in (("le", A_LE, True),
                                               ("masked_address", "abcd112233445566", True),
                                               ("foreign_peer", B_BE, False)):
            ok, output = run(exe, scenario)
            check(f"{scenario}: same-peer rule preserves the address",
                  ok and after(events(output), "connect") ==
                  [conn(1 if substituted else 0x400, 1 if substituted else 0x400, address)])

        ok, output = run(exe, "other_profiles")
        item = events(output)
        check("other profiles pass through unchanged", ok and all(
              after(item, f"other{index}") == [conn(function, function, A_BE)]
              for index, function in enumerate((2, 4, 6, 0x20, 0x401, 0x800))))
        ok, output = run(exe, "spp_call")
        check("stock SPP call passes through once", ok and
              after(events(output), "connect") == [conn(1, 1, A_BE)])
        for scenario in ("no_hfp", "hfp_error", "hfp_disconnected"):
            ok, output = run(exe, scenario)
            check(f"{scenario}: message request passes through",
                  ok and after(events(output), "connect") == [conn(0x400, 0x400, A_BE)])

        ok, output = run(exe, "limits")
        item = events(output)
        substituted = [index for index in range(8)
                       if after(item, f"c{index}") == [conn(1, 1, A_BE)]]
        check("at most three substitutions at least 20 seconds apart",
              ok and substituted == [0, 2, 3])
        check("other message requests remain unchanged",
              all(after(item, f"c{index}") == [conn(0x400, 0x400, A_BE)]
                  for index in range(8) if index not in substituted))
        ok, output = run(exe, "spp_active")
        check("active SPP blocks substitution", ok and
              after(events(output), "connect") == [conn(0x400, 0x400, A_BE)])
        ok, output = run(exe, "retry")
        sent = [event for event in events(output) if event.startswith("tx ")]
        check("retry sends exactly 20 alternating detection and SYN packets",
              ok and sent == [tx(DETECT if index % 2 == 0 else SYN, 1)
                              for index in range(20)])
        ok, output = run(exe, "echo_detection")
        sent = [event for event in events(output) if event.startswith("tx ")]
        check("an immediate iPhone detection echo stops the pending link SYN",
              ok and sent == [tx(DETECT)] and
              "RX packets=1 length=6 total=6 data=ff550200ee10" in output)
        ok, output = run(exe, "disconnect_idle")
        check("mixed disconnect is unchanged without SPP", ok and
              after(events(output), "disconnect") == ["disconnect fn=0x23 inst=0"])

    print("TOTAL", "ok" if not failures else f"{len(failures)} failures", f"({checks} checks)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
