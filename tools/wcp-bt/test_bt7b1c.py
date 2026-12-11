"""Synthetic offline checks for the V7b-1 coprocessor probe."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DETECT = "ff550200ee10"
SYN = "ff5a001d80240000e60101100007d000161e0101000202010103020" + "1d5"
A_BE, A_LE, B_BE = "112233445566", "665544332211", "112233445567"
_ack = [0xff, 0x5a, 0x00, 0x09, 0x40, 0x24, 0xc0, 0x00]
ACK = bytes(_ack + [(-sum(_ack)) & 0xff]).hex()

fails = []
count = [0]


def case(name, cond):
    count[0] += 1
    print(("ok      " if cond else "FAIL    ") + f"check {count[0]:03d}")
    if not cond:
        fails.append(name)
        print(f"  failed check {count[0]:03d}")


def build(tmp, extra=()):
    exe = tmp / ("bt4_host" + "".join(x.replace("=", "_").lstrip("-") for x in extra))
    subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-Wno-unused-function", "-DWCP_MODE=1",
                    "-DWCP_HOSTTEST", *extra, "-I", str(HERE / "test/v7b1c"),
                    str(HERE / "wcp_bt_v7b1c.c"), str(HERE / "test/v7b1c/bt7b1c_host.c"), "-o", str(exe)], check=True)
    return exe


CFG_PATH = None  # wird in main gesetzt


def run(exe, scenario, cfg="gut", chunk=None, chip=None):
    env = {"PATH": "/usr/bin:/bin"}
    if chip:
        env["WCP_CHIP"] = chip
    if cfg:
        env["WCP_CFG"] = str(CFG_PATH[cfg])
    if chunk:
        env["WCP_CFG_CHUNK"] = str(chunk)
    r = subprocess.run([str(exe), scenario], capture_output=True, text=True, env=env)
    ok = r.returncode == 0 and "TEST FAIL" not in r.stdout and "TEST end" in r.stdout
    return ok, r.stdout


def events(out):
    return [l[3:] for l in out.splitlines() if l.startswith("EV ")]


def after(evs, step):
    """Return events between this step marker and the next."""
    i = evs.index("step " + step) + 1
    j = i
    while j < len(evs) and not evs[j].startswith("step "):
        j += 1
    return evs[i:j]


def conn(r1, fn, addr, inst=0):
    return f"connect r1=0x{r1:x} fn=0x{fn:x} inst={inst} addr={addr}"


def tx(data, inst=0):
    return f"tx op=0x6200 count=3 inst={inst} len={len(data) // 2} data={data}"



# Synthetic iap2.cfg with comments, a disabled Bluetooth section, repeated IDs,
# and Wi-Fi credentials that must never appear in the identification message.
MAC = "02:00:5E:10:20:30"
CFG = f"""# Sample comment
[accessory]
name=DemoCar01
model=Model T1
manufacturer=Demo Co
serial=SN0001
firmware_version=9.8.7
hardware_version=6.5.4
current_language=de
supported_languages= de, en ,fr

[transport]
name=Lightning Connector
id=1234

# {"x" * 200}
;[bluetooth]
;enable=yes
;id=1111
;mac=AA:BB:CC:DD:EE:FF

[location]
enable=yes
name=Location
id=1234

[WiFi]
enable=yes
carplay=yes
id=2
name=WiFi
SSID=demo-network
Passphrase=demo-password
SecurityType=WPA2
Channel=1

[bluetooth]
enable=yes
id=3
name=Bluetooth
connectstatus=enable
mac={MAC}
"""
SECRETS = ("demo-network", "demo-password")
LOG_VALUES = ("DemoCar01", "Model T1", "Demo Co", "SN0001", "9.8.7", "6.5.4", MAC, MAC.replace(":", "").lower(),
              "02005e102030") + SECRETS


def txs(out):
    """Return all 0x6200 transmissions as ordered byte strings."""
    return [bytes.fromhex(m.group(1)) for m in re.finditer(r"^EV tx op=0x6200 count=3 inst=\d+ len=\d+ data=(\w*)$", out, re.M)]


def link(b):
    """Decode an iAP2 link packet independently of the probe."""
    if len(b) < 9 or b[:2] != b"\xff\x5a":
        return None
    n = int.from_bytes(b[2:4], "big")
    return {"len": n, "ctrl": b[4], "psn": b[5], "pan": b[6], "sess": b[7], "exact": len(b) == n,
            "hok": sum(b[:9]) % 256 == 0, "pok": n == 9 or sum(b[9:n]) % 256 == 0,
            "payload": b[9:n - 1] if n > 9 else b""}


def is_ack(b, psn, pan):
    k = link(b)
    return bool(k) and k["len"] == 9 and k["exact"] and k["hok"] and (k["ctrl"], k["psn"], k["pan"], k["sess"]) == (0x40, psn, pan, 0)


def tlv(b):
    out, i = [], 0
    while i < len(b):
        n, pid = int.from_bytes(b[i:i + 2], "big"), int.from_bytes(b[i + 2:i + 4], "big")
        if n < 4 or i + n > len(b):
            raise ValueError(f"TLV kaputt bei {i}")
        out.append((pid, b[i + 4:i + n]))
        i += n
    return out


def ident_of(b, psn, pan):
    """Validate a 0x1D01 data packet and return its parameters."""
    k = link(b)
    if not (k and k["exact"] and k["hok"] and k["pok"] and (k["ctrl"], k["psn"], k["pan"], k["sess"]) == (0x40, psn, pan, 1)):
        return None
    m = k["payload"]
    if m[:2] != b"\x40\x40" or int.from_bytes(m[2:4], "big") != len(m) or m[4:6] != b"\x1d\x01":
        return None
    return tlv(m[6:])


def s0(t):
    return t.encode() + b"\0"


def expected_ok(params):
    """Check the planned V7a identification TLV structure."""
    ids = [p for p, _ in params]
    d = {}
    for p, v in params:
        d.setdefault(p, []).append(v)
    words = lambda v: [int.from_bytes(v[i:i + 2], "big") for i in range(0, len(v), 2)]
    bt = tlv(d[17][0]) if 17 in d else []
    wifi = tlv(d[24][0]) if 24 in d else []
    return {
        "Reihenfolge 0–9, 12, 13×3, 17, 24": ids == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13, 13, 13, 17, 24],
        "Identität aus [accessory]": [d[i][0] for i in range(6)] == [s0("DemoCar01"), s0("Model T1"), s0("Demo Co"),
                                                                     s0("SN0001"), s0("9.8.7"), s0("6.5.4")],
        "gesendete Nachrichten 4E01 4E03 4E05 5700 5703": words(d[6][0]) == [0x4E01, 0x4E03, 0x4E05, 0x5700, 0x5703],
        "empfangene Nachrichten 4E09–4E0D 4E04 5701 5702": words(d[7][0]) == [0x4E09, 0x4E0A, 0x4E0B, 0x4E0C, 0x4E0D,
                                                                              0x4E04, 0x5701, 0x5702],
        "keine Stromabgabe, 0 mA": d[8] == [b"\0"] and d[9] == [b"\0\0"],
        "Sprachen de; de, en, fr (getrimmt)": d[12] == [s0("de")] and d[13] == [s0("de"), s0("en"), s0("fr")],
        "Bluetooth-Komponente: id 3, Name, iAP2-Verbindung, Adresse aus der Datei":
            bt == [(0, b"\0\x03"), (1, s0("Bluetooth")), (2, b""), (3, bytes.fromhex(MAC.replace(":", "")))],
        "WLAN-Komponente: id 2, Name, CarPlay": wifi == [(0, b"\0\x02"), (1, s0("WiFi")), (4, b"")],
        "keine USB-, EA- oder Ortskomponente": not ({10, 16, 22} & set(ids)),
    }


def main():
    global CFG_PATH
    tmp = Path(tempfile.mkdtemp(prefix="bt4-host-"))
    exe = build(tmp)
    exe32 = build(tmp, ("-DTX_CHUNK=32u",))
    variants = {
        "gut": CFG,
        "crlf": CFG.replace("\n", "\r\n"),
        "ohnebt": CFG[:CFG.index("[bluetooth]\nenable=yes\nid=3")],
        "btaus": CFG.replace("[bluetooth]\nenable=yes", "[bluetooth]\nenable=no"),
        "macfalsch": CFG.replace("mac=" + MAC, "mac=02:00:5E:10:20"),
        "langwert": CFG.replace("name=DemoCar01", "name=" + "W" * 70),
        "ohnewifi": CFG.replace("[WiFi]", "[WLAN]"),
        "ohnecarplay": CFG.replace("carplay=yes\n", ""),
    }
    CFG_PATH = {}
    for k, v in variants.items():
        CFG_PATH[k] = tmp / f"iap2-{k}.cfg"
        CFG_PATH[k].write_bytes(v.encode())
    case("SYN-Konstante 29 Byte", len(SYN) == 58)

    ok, out = run(exe, "normal")
    evs = events(out)
    case("normal: sauberer Lauf", ok)
    case("normal: iap2.cfg genau einmal nur lesend geöffnet und geschlossen",
         out.count("EV open /tsd/etc/sal/carplay/iap2.cfg flags=0") == 1 and out.count("EV close") == 1
         and evs.index("close") < evs.index("step pim"))
    case("normal: Konfiguration vollständig", "missing 0x0, identification 210 bytes" in out)
    case("normal: pim geht unverändert durch", after(evs, "pim") == [conn(0x20, 0x20, A_BE)])
    case("normal: msg ersetzt durch SPP (1, Adresse, 1, 0), kein Original-Aufruf",
         after(evs, "connect") == [conn(1, 1, A_BE)])
    case("normal: Log nennt Ersetzung #1", "WCP_BT: SPP substituted for message request #1" in out)
    case("normal: Log enthält keine Adresse", A_BE not in "\n".join(l for l in out.splitlines() if l.startswith("WCP_BT")))
    case("normal: SPP verbunden -> Erkennung", after(evs, "spp") == [tx(DETECT)])
    case("normal: SPP-Verbindung als eigene erkannt", "SPP connected status=0x00 instance=0 (own request)" in out)
    case("normal: vor 700 ms keine Wiederholung", after(evs, "tick100") == [])
    case("normal: nach 700 ms ohne Antwort erneut Erkennung", after(evs, "tick700") == [tx(DETECT)])
    case("normal: Trennen 0x23 -> 0x22 während der Sitzung", after(evs, "trennen23") == ["disconnect fn=0x22 inst=0"])
    case("normal: reines SPP-Trennen geht durch", after(evs, "trennen1") == ["disconnect fn=0x1 inst=0"])
    case("normal: fremdes Paket vor der Erkennung löst nichts aus", after(evs, "rxanders") == [])
    case("normal: RX nur mit Länge geloggt, ohne Daten", "WCP_BT: RX chunk #1 len=16 total=16\n" in out
         and "ff5a0010" not in out.replace("data=ff5a", ""))
    case("normal: beantwortete Erkennung -> sofort link SYN", after(evs, "rx") == [tx(SYN)])
    case("normal: Log nennt beantwortete Erkennung", "WCP_BT: detection answered; send link SYN" in out)
    case("normal: zweite Erkennung in Stufe SYN ignoriert", after(evs, "rxdetect2") == [])
    case("normal: SYN nicht vor 2000 ms wiederholt", after(evs, "tick800") == [])
    case("normal: SYN nach 2000 ms wiederholt", after(evs, "tick1300") == [tx(SYN)])
    case("normal: SYN+ACK -> ACK mit PSN 0x24 und PAN 0xc0", after(evs, "synack") == [tx(ACK)])
    case("normal: ACK-Kopfprüfsumme ergibt 0", sum(bytes.fromhex(ACK)) % 256 == 0 and len(ACK) == 18)
    case("normal: Log nennt SYN+ACK", "WCP_BT: SYN+ACK psn=0xc0; send ACK" in out)
    case("normal: nach dem ACK keine Wiederholung", after(evs, "tick5000") == [] and after(evs, "tick3000") == [])
    case("normal: Paket mit falscher Nutzdatenprüfsumme verworfen, nicht quittiert",
         after(evs, "ctrl") == [] and "payload checksum" in out)
    case("normal: wiederholtes SYN+ACK (gleiche PSN) erneut quittiert", after(evs, "synack2") == [tx(ACK)])
    case("normal: bei verbundenem SPP keine weitere Anforderung", after(evs, "connect2") == [conn(0x400, 0x400, A_BE)])
    case("normal: Sitzungsende geloggt", "session ended, RX 6 chunks/102 bytes, TX 6, stage 2, 1D00 0, 1D01 0" in out)
    case("normal: nach Sitzungsende 0x23 unverändert", after(evs, "trennen23b") == ["disconnect fn=0x23 inst=0"])

    for sc, addr, want in (("le", A_LE, True), ("maske", "abcd112233445566", True), ("fremd", B_BE, False)):
        ok, out = run(exe, sc)
        got = after(events(out), "connect")
        if want:
            case(f"{sc}: msg ersetzt, Adresse unverändert weitergegeben", ok and got == [conn(1, 1, addr)])
        else:
            case(f"{sc}: msg unverändert durchgereicht", ok and got == [conn(0x400, 0x400, addr)])

    ok, out = run(exe, "andere")
    evs = events(out)
    case("andere: hfp, avp, hfp+avp, pim, 0x401, 0x800 unverändert",
         ok and all(after(evs, f"a{k}") == [conn(f, f, A_BE)] for k, f in enumerate((2, 4, 6, 0x20, 0x401, 0x800))))

    ok, out = run(exe, "funktionspp")
    case("funktionspp: nur durchgereicht", ok and after(events(out), "connect") == [conn(1, 1, A_BE)])

    for sc in ("ohnehfp", "hfpstatus", "hfpgetrennt"):
        ok, out = run(exe, sc)
        case(f"{sc}: nur Original, keine SPP-Anforderung", ok and after(events(out), "connect") == [conn(0x400, 0x400, A_BE)])
    ok, out = run(exe, "hfpgetrennt")
    case("hfpgetrennt: Trennung geloggt", "WCP_BT: hands-free disconnected" in out)

    ok, out = run(exe, "grenze")
    evs = events(out)
    spp = [s for s in range(8) if after(evs, f"c{s}") == [conn(1, 1, A_BE)]]
    # Times from c0: 0, 5 s, 20 s, 40 s, 59.999 s, 60 s, 80 s, 100 s
    case("grenze: Ersetzung bei 0, 20 s, 40 s, dann Schluss (OUT_MAX 3, Abstand 20 s)",
         ok and spp == [0, 2, 3])
    case("grenze: sonst genau ein unveränderter Aufruf",
         all(after(evs, f"c{s}") == [conn(0x400, 0x400, A_BE)] for s in range(8) if s not in spp))

    ok, out = run(exe, "sppverbunden")
    case("sppverbunden: keine Anforderung bei laufender SPP-Sitzung", ok and after(events(out), "connect") == [conn(0x400, 0x400, A_BE)])

    ok, out = run(exe, "wiederholung")
    sends = [e for e in events(out) if e.startswith("tx ")]
    case("wiederholung: ohne Antwort genau 40 Erkennungen auf Instanz 1 (MAX_SENDS)", ok and sends == [tx(DETECT, inst=1)] * 40)

    ok, out = run(exe, "synwiederholung")
    sends = [e for e in events(out) if e.startswith("tx ")]
    case("synwiederholung: Erkennung, dann 39 SYN bis MAX_SENDS", ok and sends == [tx(DETECT)] + [tx(SYN)] * 39)
    case("synwiederholung: Grenze geloggt", "send limit 40 reached" in out)

    ok, out = run(exe, "falsch")
    evs = events(out)
    case("falsch: sauberer Lauf", ok)
    for st, what in (("synackfrueh", "SYN+ACK vor der Erkennung"), ("detect5", "zu kurze Erkennung"),
                     ("pruefsumme", "falsche Kopfprüfsumme"), ("pan", "PAN quittiert nicht den SYN"),
                     ("nurack", "nur ACK-Bit"), ("kurz", "unvollständiger Kopf")):
        case(f"falsch: {what} löst nichts aus", after(evs, st) == [])
    case("falsch: Erkennung (Rest der zu kurzen ergänzt nichts Falsches) -> SYN", after(evs, "detect") == [tx(SYN)])
    case("falsch: danach gültiges SYN+ACK (hinter Resten im Puffer) -> ACK", after(evs, "gut") == [tx(ACK)])

    # ---- V7a identification ----
    ok, out = run(exe, "ident")
    evs = events(out)
    case("ident: sauberer Lauf", ok)
    s1 = txs("\n".join("EV " + e for e in after(evs, "s1")))
    params = ident_of(s1[0], 0x25, 0xc1) if len(s1) == 1 else None
    case("ident: 0x1D00 -> genau ein Datenpaket 0x1D01 (PSN 0x25, PAN 0xc1, Sitzung 1), kein Extra-ACK",
         params is not None)
    for name, good in (expected_ok(params).items() if params else []):
        case(f"ident: 0x1D01 {name}", good)
    case("ident: Paketgröße 220 Byte (210 + Kopf und Prüfsumme, < TX_CHUNK 667, eine Sendung)",
         len(s1) == 1 and len(s1[0]) == 220)
    case("ident: keine Zugangsdaten im Paket", all(x.encode() not in s1[0] for x in SECRETS) if s1 else False)
    case("ident: vor 2000 ms keine Wiederholung", after(evs, "t1000") == [])
    case("ident: nach 2000 ms ohne ACK dieselbe 0x1D01 erneut",
         [bytes.fromhex(e.split("data=")[1]) for e in after(evs, "t1100")] == s1)
    dup = txs("\n".join("EV " + e for e in after(evs, "dup")))
    case("ident: doppelte 0x1D00 (gleiche PSN) -> nur ACK (PSN 0x25, PAN 0xc1)", len(dup) == 1 and is_ack(dup[0], 0x25, 0xc1))
    case("ident: ACK des Telefons -> nichts gesendet, Log nennt 2 Sendungen",
         after(evs, "ack25") == [] and "packet psn=0x25 acknowledged after 2 sends" in out)
    case("ident: nach dem ACK keine Wiederholung", after(evs, "t5000") == [])
    for st, pan, what in (("acc", 0xc2, "0x1D02"), ("accdup", 0xc2, "doppelte 0x1D02"), ("auth", 0xc3, "0xAA00")):
        t = txs("\n".join("EV " + e for e in after(evs, st)))
        case(f"ident: {what} -> ACK (PSN 0x25, PAN {pan:#x})", len(t) == 1 and is_ack(t[0], 0x25, pan))
    case("ident: 0x1D02 als angenommen geloggt", "IdentificationAccepted (0x1D02)" in out)
    case("ident: 0xAA00 geloggt, kein Zertifikat, danach nur Chiptest (nichts an das Telefon)",
         "V7b-1c sends no certificate, chip test pending" in out
         and [e for e in after(evs, "t3000") if not e.startswith("chip ")] == []
         and "chip lock" in after(evs, "t3000"))
    s2 = txs("\n".join("EV " + e for e in after(evs, "s2")))
    p2 = ident_of(s2[0], 0x26, 0xc4) if len(s2) == 1 else None
    case("ident: neue 0x1D00 -> zweite 0x1D01 mit PSN 0x26, gleicher Inhalt", p2 is not None and p2 == params)
    case("ident: ACK für 0x26 -> nichts", after(evs, "ack26") == [])
    t = txs("\n".join("EV " + e for e in after(evs, "s3")))
    case("ident: dritte 0x1D00 über ID_MAX -> nur ACK (0x26/0xc5)", len(t) == 1 and is_ack(t[0], 0x26, 0xc5)
         and "identification limit 2 reached" in out)
    t = txs("\n".join("EV " + e for e in after(evs, "rej")))
    case("ident: 0x1D03 -> ACK, nur Parameter-IDs geloggt", len(t) == 1 and is_ack(t[0], 0x26, 0xc6)
         and "IdentificationRejected (0x1D03), parameter IDs 00030011" in out)
    case("ident: Sitzungsende mit Zählern (doppelte 0x1D00 und 0x1D02 nur als Wiederholung gezählt)", "1D00 3, 1D01 2, result 2, AA00 1, discarded 0/2/0/0" in out)
    logs = "\n".join(l for l in out.splitlines() if l.startswith("WCP_BT"))
    case("ident: Log ohne Werte aus der Datei (Identität, Adresse, SSID, Passphrase)",
         not any(v.lower() in logs.lower() for v in LOG_VALUES))
    case("ident: alle Pakete mit gültigen Prüfsummen", all(link(b) is None or (link(b)["hok"] and link(b)["pok"]) for b in txs(out)))

    for variant, chunk, what in (("crlf", None, "CRLF-Zeilenenden"), ("gut", 7, "Lesestücke zu 7 Byte"),
                                 ("crlf", 1, "CRLF und Lesestücke zu 1 Byte")):
        ok2, out2 = run(exe, "ident", variant, chunk)
        s = txs("\n".join("EV " + e for e in after(events(out2), "s1")))
        case(f"cfg {what}: dieselbe 0x1D01", ok2 and s == s1)
    for variant, what in (("ohnebt", "ohne [bluetooth]"), ("btaus", "[bluetooth] enable=no"),
                          ("macfalsch", "ungültige Adresse"), ("langwert", "zu langer Wert"),
                          ("ohnewifi", "ohne [WiFi]"), (None, "Datei fehlt")):
        ok2, out2 = run(exe, "ident", variant)
        s = txs("\n".join("EV " + e for e in after(events(out2), "s1")))
        case(f"cfg {what}: keine 0x1D01, nur ACK", ok2 and len(s) == 1 and is_ack(s[0], 0x24, 0xc1)
             and "no identification from iap2.cfg" in out2)
    ok2, out2 = run(exe, "ident", "langwert")
    case("cfg zu langer Wert: gezählt", "values too long 1" in out2)
    ok2, out2 = run(exe, "ident", None)
    case("cfg Datei fehlt: Fehler 1 geloggt, kein close", "iap2.cfg error 1" in out2 and "EV close" not in out2)
    ok2, out2 = run(exe, "ident", "ohnecarplay")
    s = txs("\n".join("EV " + e for e in after(events(out2), "s1")))
    p = ident_of(s[0], 0x25, 0xc1) if len(s) == 1 else None
    case("cfg ohne carplay=yes: WLAN-Komponente ohne TransportSupportsCarPlay",
         p is not None and tlv(dict(p)[24]) == [(0, b"\0\x02"), (1, s0("WiFi"))])
    case("cfg: überlange Kommentarzeile übersprungen", "lines skipped 1" in out)

    ok, out = run(exe, "aufgeben")
    evs = events(out)
    sends = [after(evs, f"t{k}") for k in range(5)]
    case("aufgeben: höchstens 3 Sendungen (DATA_TRIES), danach Schluss",
         ok and len(sends[0]) == 1 and len(sends[1]) == 1 and sends[2:] == [[], [], []]
         and "unacknowledged after 3 sends; stopping" in out)
    t = txs("\n".join("EV " + e for e in after(evs, "dup")))
    case("aufgeben: danach doppelte 0x1D00 -> nur ACK (0x25/0xc1)", len(t) == 1 and is_ack(t[0], 0x25, 0xc1))

    ok, out = run(exe, "geteilt")
    evs = events(out)
    t = txs("\n".join("EV " + e for e in after(evs, "teil3")))
    case("geteilt: 0x1D00 in drei Teilen -> erst nach dem letzten Teil die 0x1D01",
         ok and after(evs, "teil1") == [] and after(evs, "teil2") == [] and len(t) == 1 and ident_of(t[0], 0x25, 0xc1) == params)
    t = txs("\n".join("EV " + e for e in after(evs, "doppelt")))
    case("geteilt: zwei Pakete in einem Teil -> beide ausgewertet, ein ACK bis 0xc3",
         len(t) == 1 and is_ack(t[0], 0x25, 0xc3) and "IdentificationAccepted" in out and "0xAA00" in out)

    ok, out = run(exe, "fehler")
    evs = events(out)
    case("fehler: sauberer Lauf", ok)
    for st, what in (("nutzsumme", "falsche Nutzdatenprüfsumme"), ("kopfsumme", "falsche Kopfprüfsumme"),
                     ("laenge", "Länge über RX_MAX"), ("laenge8", "Länge unter 9"), ("folge", "PSN außer der Reihe")):
        case(f"fehler: {what} -> nichts gesendet", after(evs, st) == [])
    t = txs("\n".join("EV " + e for e in after(evs, "sitzung")))
    case("fehler: 0x1D00 in Sitzung 2 -> nur ACK, keine 0x1D01", len(t) == 1 and is_ack(t[0], 0x24, 0xc1))
    t = txs("\n".join("EV " + e for e in after(evs, "steuer")))
    case("fehler: Steuernachricht mit falscher Länge -> nur ACK", len(t) == 1 and is_ack(t[0], 0x24, 0xc2)
         and "invalid control message" in out)
    t = txs("\n".join("EV " + e for e in after(evs, "gut")))
    case("fehler: danach gültige 0x1D00 -> 0x1D01 (PSN 0x25, PAN 0xc3)", len(t) == 1 and ident_of(t[0], 0x25, 0xc3) == params)
    case("fehler: RST -> danach nichts mehr, auch keine Wiederholung",
         after(evs, "rst") == [] and after(evs, "nachrst") == [] and after(evs, "t3000") == [] and "phone RST" in out)

    ok, out = run(exe, "fluss")
    evs = events(out)
    t = txs("\n".join("EV " + e for e in after(evs, "weiter")))
    case("fluss: angehalten nichts gesendet, andere Instanz ändert nichts",
         ok and after(evs, "stopp") == [] and after(evs, "s1") == [] and after(evs, "t3000") == [] and after(evs, "andere") == [])
    case("fluss: nach Freigabe die 0x1D01", len(t) == 1 and ident_of(t[0], 0x25, 0xc1) == params)

    ok, out = run(exe32, "teile")
    evs = events(out)
    a1 = txs("\n".join("EV " + e for e in after(evs, "s1")))
    a2 = txs("\n".join("EV " + e for e in after(evs, "weiter")))
    case("teile (TX_CHUNK 32): erst 4 Teile (PUMP_BATCH), angehalten nichts, dann der Rest",
         ok and len(a1) == 4 and all(len(x) == 32 for x in a1) and after(evs, "stopp") == [] and after(evs, "t10") == []
         and len(a2) == 3 and after(evs, "t20") == [])
    whole = b"".join(a1 + a2)
    case("teile: zusammengesetzt dieselbe 0x1D01", ident_of(whole, 0x25, 0xc1) == params and len(whole) == 220)

    ok, out = run(exe32, "mitten")
    evs = events(out)
    case("mitten: SPP-Trennung mitten in der 0x1D01 -> kein Rest mehr", ok and len(after(evs, "s1")) == 4
         and after(evs, "trennen") == [] and after(evs, "t10") == [])
    case("mitten: neue Sitzung beginnt frisch mit der Erkennung", after(evs, "neu") == [tx(DETECT)]
         and after(evs, "neudetect") == [tx(SYN)] and after(evs, "neusynack") == [tx(ACK)])
    b1 = txs("\n".join("EV " + e for e in after(evs, "neus1") + after(evs, "neut10")))
    case("mitten: danach vollständige 0x1D01 wieder mit PSN 0x25", ident_of(b"".join(b1), 0x25, 0xc1) == params)

    ok, out = run(exe, "txfehler")
    evs = events(out)
    case("txfehler: Fehlerstatus in 0x6200 -> nichts mehr gesendet",
         ok and after(evs, "s1") == [] and after(evs, "t3000") == [] and "send error" in out)

    # ---- V7b-1c: Chiptest über /dev/i2c99 (Lesen per SENDRECV, Vorprobe, 50 kHz nur nach Fehlschlag) ----
    def fnv(b):
        h = 0x811c9dc5
        for x in b:
            h = ((h ^ x) * 0x01000193) & 0xFFFFFFFF
        return h
    cert = bytes((i * 7 + 3) & 0xFF for i in range(908))
    seq_ops = (["chip read 0x00 len=4", "chip read 0x30 len=2"]
               + [f"chip read 0x{0x31 + k:02x} len={128 if k < 7 else 12}" for k in range(8)]
               + ["chip read 0x04 len=4", "chip write 0x20 len=22", "chip write 0x10 = 01",
                  "chip read 0x10 len=1", "chip read 0x11 len=2", "chip read 0x12 len=128"])
    want_ops = ["chip open flags=2", "chip lock", "chip read 0x00 len=1"] + seq_ops + ["chip unlock"]
    def chip_ops(evs, st):
        return [e for e in after(evs, st) if e.startswith("chip ")]
    ok, out = run(exe, "chip")
    evs = events(out)
    case("chip: sauberer Lauf (Kopf, Sperre, Register, kein Zugriff aus dem Handler)", ok)
    case("chip: 0xAA00 -> nur ACK, vor 500 ms kein Chipzugriff",
         len(after(evs, "auth")) == 1 and after(evs, "auth")[0].startswith("tx ") and after(evs, "t100") == [])
    ops = chip_ops(evs, "t450")
    case("chip: nach 550 ms Vorprobe, dann genau die Registerfolge wie mm-ipod, ohne Taktänderung",
         ops[:-1] == want_ops and ops[-1].startswith("chip close") and not any("speed" in e for e in ops))
    case("chip: dabei nichts an das Telefon", [e for e in after(evs, "t450") if not e.startswith("chip ")] == [])
    case("chip: Log mit Vorprobe ok, Version, Länge 908, FNV wie unabhängig berechnet, Status 0x10, Signatur 128",
         "chip test #1: preflight register 0x00 (SENDRECV): result 0, value 0x05, attempts 1" in out
         and f"chip test #1 completed (stop 0), clock unchanged, version 05010200, certificate 908 bytes FNV "
         f"0x{fnv(cert):x}, status 0x10, signature 128 bytes" in out and "chip test #1: UNLOCK 0" in out)
    case("chip: Signatur wartet auf den rechnenden Chip (Fehlversuche > 0)",
         re.search(r"chip step 7 register 0x10: result 0, attempts (\d+)", out) is not None
         and int(re.search(r"chip step 7 register 0x10: result 0, attempts (\d+)", out).group(1)) > 1)
    case("chip: zweites 0xAA00 derselben Sitzung -> kein zweiter Test",
         not any(e.startswith("chip ") for e in after(evs, "auth2") + after(evs, "t1000") + after(evs, "ende"))
         and "chip test already pending in this session" in out)
    ops2 = chip_ops(evs, "neut1000")
    case("chip: neue eigene Sitzung -> Test #2 mit derselben Folge",
         ops2[:-1] == want_ops and "chip test #2 completed (stop 0), clock unchanged" in out)
    case("chip: Lesen nur per SENDRECV, kein SEND aus nur dem Registerbyte (Brücke: EIO)",
         "TEST FAIL" not in out and not any(e.startswith("chip reg") for e in evs))
    case("chip: Log ohne Zertifikats- oder Signaturbytes", cert[:8].hex() not in out and bytes(range(0xa5, 0xad)).hex() not in out)
    ok, out = run(exe, "chipmehr")
    evs = events(out)
    case("chipmehr: 0xAA00 auf fremder Instanz 1 -> kein Chipzugriff",
         ok and chip_ops(evs, "inst1t1000") == [] and "chip test not on foreign SPP instance" in out)
    n = [sum(1 for e in after(evs, f"s{k}t1000") if e == "chip lock") for k in range(1, 5)]
    case("chipmehr: vier eigene Sitzungen -> Tests #1–#3, die vierte nicht (Grenze je Start)",
         n == [1, 1, 1, 0] and "chip test #3 completed" in out and "chip test #4" not in out
         and "chip test per-start limit reached" in out)
    ok, out = run(exe, "chip", chip="keinopen")
    case("chip keinopen: open scheitert -> geloggt, kein devctl", ok and "chip test #1: open failed" in out
         and not any(e.startswith(("chip lock", "chip reg", "chip speed")) for e in events(out)))
    ok, out = run(exe, "chip", chip="lockfehl")
    ops = [e for e in events(out) if e.startswith("chip ")]
    case("chip lockfehl: LOCK-Fehler -> keine Übertragung, kein Takt, close", ok and "chip test #1: LOCK 16" in out
         and ops[1:] and ops[1] == "chip lock -> 16" and ops[2].startswith("chip close")
         and len(ops) == 6 and ops[3:5] == ["chip open flags=2", "chip lock -> 16"])
    ok, out = run(exe, "chip", chip="nack")
    evs = events(out)
    ops = chip_ops(evs, "t450")
    m = re.search(r"chip step 1 register 0x00: result 5, attempts (\d+), (\d+) ms", out)
    case("chip nack: Vorprobe 20 Versuche, dann genau einmal Takt 50000, Schritt 1 nach 200 Versuchen ab",
         ok and "chip test #1: preflight register 0x00 (SENDRECV): result 5, value 0x00, attempts 20" in out
         and ops.count("chip speed 50000") == 1 and ops.index("chip speed 50000") < ops.index("chip unlock")
         and "set bus speed 50000 Hz: 0" in out and m is not None and int(m.group(1)) == 200
         and "chip test #1 stopped (stop 1), clock 50000 set" in out and "chip test #1: UNLOCK 0" in out
         and "chip step 2" not in out)
    tot = re.search(r"chip test #1: UNLOCK 0, total (\d+) ms", out)
    case("chip nack: gesamte Sperrzeit unter 3,5 s", tot is not None and int(tot.group(1)) < 3500)
    ok, out = run(exe, "chip", chip="takt")
    evs = events(out)
    ops = chip_ops(evs, "t450")
    case("chip takt: Chip antwortet erst mit 50 kHz -> Vorprobe scheitert, Takt gesetzt, Folge vollständig",
         ok and ops[:3] == ["chip open flags=2", "chip lock", "chip speed 50000"]
         and ops[3:-1] == seq_ops + ["chip unlock"]
         and f"chip test #1 completed (stop 0), clock 50000 set, version 05010200, certificate 908 bytes FNV "
         f"0x{fnv(cert):x}" in out)
    ops2 = chip_ops(evs, "neut1000")
    case("chip takt: Test #2 nach gesetztem Takt -> Vorprobe ok, kein zweites Setzen",
         ops2[:-1] == want_ops and "chip test #2 completed (stop 0), clock unchanged" in out)
    ok, out = run(exe, "chip", chip="taktfehl")
    ops = [e for e in events(out) if e.startswith("chip ")]
    case("chip taktfehl: SET_BUS_SPEED scheitert -> keine Registerfolge, UNLOCK, close",
         ok and "set bus speed 50000 Hz: 22" in out and "chip step" not in out
         and "chip unlock" in ops and ops[-1].startswith("chip close") and "chip test #1: UNLOCK 0" in out)
    ok, out = run(exe, "chip", chip="langsam")
    case("chip langsam: Signatur nie completed -> stop in Schritt 7 nach 200 Versuchen (wie mm-ipod), UNLOCK",
         ok and re.search(r"chip step 7 register 0x10: result 5, attempts 200, 1000 ms", out) is not None
         and "stop 1" in out and "UNLOCK 0" in out and "chip step 8" not in out)
    ok, out = run(exe, "chip", chip="zaeh")
    seq = re.search(r"chip test #1 stopped \(stop 1\).*sequence (\d+) ms", out)
    case("chip zaeh: Gesamtgrenze 3000 ms der Folge greift (höchstens eine Pause darüber), UNLOCK",
         ok and seq is not None and 3000 <= int(seq.group(1)) <= 3005 and "UNLOCK 0" in out)
    ok, out = run(exe, "chip", chip="zertlang")
    case("chip zertlang: Länge 2000 > 1280 -> stop 2 nach Schritt 2, kein Zertifikat gelesen",
         ok and "stop 2" in out and "certificate 2000 bytes FNV 0x0" in out and "chip step 3" not in out)
    ok, out = run(exe, "chip", chip="fehlerbit")
    case("chip fehlerbit: status 0x80 -> stop 3, Signatur nicht gelesen",
         ok and "stop 3" in out and "status 0x80" in out and "chip step 8" not in out)
    ok, out = run(exe, "chip", chip="busy")
    case("chip busy: je drei Fehlversuche -> Vorprobe ok ohne Takt, trotzdem vollständig",
         ok and "chip test #1 completed (stop 0), clock unchanged" in out and f"FNV 0x{fnv(cert):x}" in out
         and "chip speed" not in out)

    ok, out = run(exe, "trennenohne")
    case("trennenohne: ohne SPP-Sitzung 0x23 unverändert", ok and after(events(out), "trennen") == ["disconnect fn=0x23 inst=0"])

    print(f"\n{count[0] - len(fails)}/{count[0]} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
