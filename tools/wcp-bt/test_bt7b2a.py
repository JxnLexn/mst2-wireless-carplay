"""Synthetic offline checks for V7b-2a serialized radio transfers.

The host fixture simulates the radio module and MFi coprocessor. It uses no
vehicle connection, private certificate, or real hotspot credentials.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_FILE = "wcp_bt_v7b2a.c"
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


def build(tmp, extra=()):
    exe = tmp / ("bt4_host" + "".join(x.replace("=", "_").lstrip("-") for x in extra))
    subprocess.run(["clang", "-std=c11", "-Wall", "-Werror", "-Wno-unused-function", "-DWCP_MODE=1",
                    "-DWCP_HOSTTEST", *extra, "-I", str(HERE / "test/v7b2a"),
                    str(HERE / SOURCE_FILE), str(HERE / "test/v7b2a/bt7b2a_host.c"), "-o", str(exe)], check=True)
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
    # Das Modul lehnt eine 0x6200 vor der Bestätigung der vorigen ab (V7b-2 am Fahrzeug); kommt nie vor.
    ok = (r.returncode == 0 and "TEST FAIL" not in r.stdout and "TEST end" in r.stdout
          and "EV module rejected (" not in r.stdout)
    return ok, r.stdout


def events(out):
    return [l[3:] for l in out.splitlines() if l.startswith("EV ")]


def after(evs, step):
    """Ereignisse zwischen „step step“ und dem nächsten Schritt."""
    i = evs.index("step " + step) + 1
    j = i
    while j < len(evs) and not evs[j].startswith("step "):
        j += 1
    return evs[i:j]


def conn(r1, fn, addr, inst=0):
    return f"connect r1=0x{r1:x} fn=0x{fn:x} inst={inst} addr={addr}"


def tx(data, inst=0):
    return f"tx op=0x6200 count=3 inst={inst} len={len(data) // 2} data={data}"



# Synthetische iap2.cfg im Aufbau der Fahrzeugdatei (Kommentare, auskommentierter Abschnitt
# [bluetooth], gleiche id in [transport]/[location], [WiFi] mit SSID/Passphrase vor [bluetooth]).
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
    """Daten aller 0x6200-Sendungen als Bytes, in Reihenfolge."""
    return [bytes.fromhex(m.group(1)) for m in re.finditer(r"^EV tx op=0x6200 count=3 inst=\d+ len=\d+ data=(\w*)$", out, re.M)]


def link(b):
    """iAP2-Link-Paket zerlegen (unabhängig von der Probe)."""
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
    """Prüft ein Datenpaket mit 0x1D01 und liefert die Parameterliste (oder None)."""
    k = link(b)
    if not (k and k["exact"] and k["hok"] and k["pok"] and (k["ctrl"], k["psn"], k["pan"], k["sess"]) == (0x40, psn, pan, 1)):
        return None
    m = k["payload"]
    if m[:2] != b"\x40\x40" or int.from_bytes(m[2:4], "big") != len(m) or m[4:6] != b"\x1d\x01":
        return None
    return tlv(m[6:])


def tlv_bytes(params):
    return b"".join((4 + len(v)).to_bytes(2, "big") + p.to_bytes(2, "big") + v for p, v in params)


def s0(t):
    return t.encode() + b"\0"


def expected_ok(params):
    """Beabsichtigter Aufbau der V7a-0x1D01 (Testplan V7, Abschnitt „V7a-Nachricht“)."""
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
    exe7c = build(tmp, ("-DWCP_V7C=1",))
    variants = {
        "gut": CFG,
        "crlf": CFG.replace("\n", "\r\n"),
        "ohnebt": CFG[:CFG.index("[bluetooth]\nenable=yes\nid=3")],
        "btaus": CFG.replace("[bluetooth]\nenable=yes", "[bluetooth]\nenable=no"),
        "macfalsch": CFG.replace("mac=" + MAC, "mac=02:00:5E:10:20"),
        "langwert": CFG.replace("name=DemoCar01", "name=" + "W" * 70),
        "ohnewifi": CFG.replace("[WiFi]", "[WLAN]"),
        "ohnecarplay": CFG.replace("carplay=yes\n", ""),
        "ohnessid": CFG.replace("SSID=demo-network\n", ""),
        "sicherheitfalsch": CFG.replace("SecurityType=WPA2", "SecurityType=WPA3"),
        "kanalfalsch": CFG.replace("Channel=1\n", "Channel=36\n"),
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
    case("normal: beantwortete Erkennung -> sofort Link-SYN", after(evs, "rx") == [tx(SYN)])
    case("normal: Log nennt beantwortete Erkennung", "WCP_BT: detection answered; send link SYN" in out)
    case("normal: zweite Erkennung in Stufe SYN ignoriert", after(evs, "rxdetect2") == [])
    case("normal: SYN nicht vor 2000 ms wiederholt", after(evs, "tick800") == [])
    case("normal: SYN nach 2000 ms wiederholt", after(evs, "tick1300") == [tx(SYN)])
    case("normal: SYN+ACK -> ACK mit PSN 0x24 und PAN 0xc0", after(evs, "synack") == [tx(ACK)])
    case("normal: ACK-Kopfprüfsumme ergibt 0", sum(bytes.fromhex(ACK)) % 256 == 0 and len(ACK) == 18)
    case("normal: Log nennt SYN+ACK", "WCP_BT: SYN+ACK psn=0xc0; send ACK" in out)
    case("normal: nach dem ACK keine Wiederholung", after(evs, "tick5000") == [] and after(evs, "tick3000") == [])
    case("normal: Paket mit falscher payload checksum verworfen, nicht quittiert",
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
    # Zeiten ab c0: 0, 5 s, 20 s, 40 s, 59,999 s, 60 s, 80 s, 100 s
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

    # ---- V7a: Identifikation ----
    ok, out = run(exe, "ident", chip="keinopen")  # Chip-Ablauf eigens unter „chip“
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
    case("ident: 0xAA00 geloggt, Zertifikat vorgemerkt; Chip nicht erreichbar -> nichts an das Telefon",
         "RequestAuthenticationCertificate (0xAA00), certificate pending" in out
         and after(evs, "auth")[-1:] == ["chip open flags=2"] and after(evs, "t3000") == []
         and "chip #1: open failed" in out)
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
    case("ident: Sitzungsende mit Zählern (doppelte 0x1D00 und 0x1D02 nur als Wiederholung gezählt)", "1D00 3, 1D01 2, result 2, AA00 1, AA01 0, AA02 0, AA03 0, authentication 0, discarded 0/2/0/0" in out)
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
         len(t) >= 1 and is_ack(t[0], 0x25, 0xc3) and not any(is_ack(b, 0x25, 0xc2) for b in t)
         and "IdentificationAccepted" in out and "0xAA00" in out)

    ok, out = run(exe, "fehler")
    evs = events(out)
    case("fehler: sauberer Lauf", ok)
    for st, what in (("nutzsumme", "falsche payload checksum"), ("kopfsumme", "falsche Kopfprüfsumme"),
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
    parts = [txs("\n".join("EV " + e for e in after(evs, st))) for st in
             ("s1", "t10", "cfm1", "stopp", "cfm2", "weiter", "cfm3", "cfm4", "cfm5", "cfm6", "cfm7", "t20")]
    case("teile (TX_CHUNK 32): je Bestätigung genau ein Teil, ohne Bestätigung keiner, angehalten keiner (V7b-2a)",
         ok and [len(x) for x in parts] == [1, 0, 1, 0, 0, 1, 1, 1, 1, 1, 0, 0]
         and [len(b) for x in parts for b in x] == [32] * 6 + [28])
    whole = b"".join(b for x in parts for b in x)
    case("teile: zusammengesetzt dieselbe 0x1D01", ident_of(whole, 0x25, 0xc1) == params and len(whole) == 220)

    ok, out = run(exe32, "mitten")
    evs = events(out)
    case("mitten: SPP-Trennung mitten in der 0x1D01 -> kein Rest mehr, auch nicht nach später Bestätigung",
         ok and len(after(evs, "s1")) == 1 and len(after(evs, "cfm1")) == 1
         and after(evs, "trennen") == [] and after(evs, "spaet") == [] and after(evs, "t10") == [])
    case("mitten: neue Sitzung beginnt frisch mit der Erkennung", after(evs, "neu") == [tx(DETECT)]
         and after(evs, "neudetect") == [tx(SYN)] and after(evs, "neusynack") == [tx(ACK)])
    b1 = txs("\n".join("EV " + e for e in after(evs, "neus1") + after(evs, "neucfm")))
    case("mitten: danach vollständige 0x1D01 wieder mit PSN 0x25", ident_of(b"".join(b1), 0x25, 0xc1) == params)

    ok, out = run(exe, "warten")
    evs = events(out)
    case("warten: ohne Bestätigung der Erkennung kein Link-SYN, auch nicht nach 1999 ms (V7b-2a)",
         ok and after(evs, "detect") == [] and after(evs, "t1999") == [] and "no TX confirmation" not in
         out.split("EV step t2")[0])
    case("warten: nach 2000 ms Abbruch geloggt, danach auch mit Bestätigung und SYN+ACK nichts mehr",
         after(evs, "t2") == [] and after(evs, "spaet") == [] and "no TX confirmation after 2000 ms; stopping transmission" in out)

    ok, out = run(exe, "txfehler")
    evs = events(out)
    case("txfehler: Fehlerstatus in 0x6200 -> nichts mehr gesendet",
         ok and after(evs, "s1") == [] and after(evs, "t3000") == [] and "send error" in out)

    # ---- V7b-2: MFi-Authentifizierung über /dev/i2c99 (Lesen per SENDRECV, Vorprobe, 50 kHz nur nach Fehlschlag) ----
    def fnv(b):
        h = 0x811c9dc5
        for x in b:
            h = ((h ^ x) * 0x01000193) & 0xFFFFFFFF
        return h
    cert = bytes((i * 7 + 3) & 0xFF for i in range(908))
    chal1 = bytes.fromhex("102132435465768798a9bacbdcedfe0f1e2d3c4b")
    chal2 = bytes.fromhex("5a69788796a5b4c3d2e1f0011223344556677889")
    sig = lambda c: bytes((0xa5 ^ i ^ c[i % 20]) & 0xFF for i in range(128))
    cert_ops = (["chip read 0x00 len=4", "chip read 0x30 len=2"]
                + [f"chip read 0x{0x31 + k:02x} len={128 if k < 7 else 12}" for k in range(8)])
    sign_ops = ["chip write 0x20 len=22", "chip write 0x10 = 01", "chip read 0x10 len=1",
                "chip read 0x11 len=2", "chip read 0x12 len=128"]
    head_ops = ["chip open flags=2", "chip lock", "chip read 0x00 len=1"]

    def chip_ops(evs, st):
        return [e for e in after(evs, st) if e.startswith("chip ")]

    def ops_ok(ops, body):
        return ops[:-1] == head_ops + body + ["chip unlock"] and bool(ops) and ops[-1].startswith("chip close")

    def phone(evs, st):
        """An das Telefon gesendete Daten nach einem Schritt, zu Paketen zusammengesetzt."""
        out, cur = [], b""
        for b in txs("\n".join("EV " + e for e in after(evs, st))):
            cur += b
            k = link(cur)
            if k is None or len(cur) >= k["len"]:
                out.append(cur)
                cur = b""
        return out + ([cur] if cur else [])

    def pd(evs, st):
        """Wie phone, aber ohne reine Link-ACKs (9 Byte): die Datenpakete eines Schritts."""
        return [b for b in phone(evs, st) if len(b) != 9]

    def order(out, *parts):
        """Die Zeilen mit parts[0], parts[1], ... kommen in dieser Reihenfolge vor (jeweils die erste danach)."""
        lines, i = out.splitlines(), 0
        for x in parts:
            while i < len(lines) and x not in lines[i]:
                i += 1
            if i == len(lines):
                return False
            i += 1
        return True

    def auth_of(b, psn, pan, mid):
        """Datenpaket mit Steuernachricht mid und genau einem Parameter 0 -> dessen Inhalt."""
        k = link(b)
        if not (k and k["exact"] and k["hok"] and k["pok"] and (k["ctrl"], k["psn"], k["pan"], k["sess"]) == (0x40, psn, pan, 1)):
            return None
        m = k["payload"]
        if m[:2] != b"\x40\x40" or int.from_bytes(m[2:4], "big") != len(m) or int.from_bytes(m[4:6], "big") != mid:
            return None
        p = tlv(m[6:])
        return p[0][1] if len(p) == 1 and p[0][0] == 0 else None

    ok, out = run(exe, "chip")
    evs = events(out)
    case("chip: sauberer Lauf (Kopf, Sperre, Register, kein Zugriff aus dem Handler)", ok)
    ph = pd(evs, "auth")
    case("chip: 0xAA00 -> ACK (0x25/0xc3), Zertifikat vorgemerkt",
         [is_ack(b, 0x25, 0xc3) for b in phone(evs, "auth")][:1] == [True]
         and "RequestAuthenticationCertificate (0xAA00), certificate pending" in out)
    case("chip: Chipzugriff erst nach der Bestätigung des ACK durch das Modul (V7b-2a)",
         order(out, "data=ff5a00094025c30076", "TX confirmation instance=0 status=0", "EV chip open"))
    ops = chip_ops(evs, "auth")
    case("chip: danach Vorprobe und Zertifikatsfolge wie mm-ipod, ohne Taktänderung",
         ops_ok(ops, cert_ops) and not any("takt" in e for e in ops))
    case("chip: danach genau ein Datenpaket 0xAA01 (PSN 0x26, PAN 0xc3) mit dem Zertifikat als Parameter 0",
         len(ph) == 1 and auth_of(ph[0], 0x26, 0xc3, 0xAA01) == cert)
    case("chip: 0xAA01 ist 928 Byte, in zwei 0x6200-Teilen (667 + 261)",
         [len(b) for b in txs("\n".join("EV " + e for e in after(evs, "auth")))] == [9, 667, 261] and len(ph[0]) == 928)
    case("chip: zweiter Teil erst nach der Bestätigung des ersten, keine Ablehnung durch das Modul (V7b-2a)",
         order(out, "len=667 data=ff5a03a04026", "TX confirmation instance=0 status=0", "len=261 data=")
         and "EV module rejected (" not in out)
    case("chip: weder TX confirmation noch Zeit danach lösen etwas aus", after(evs, "t100") == [] and after(evs, "cfm") == [])
    case("chip: Chip-Abschnitt vor dem Senden abgeschlossen (UNLOCK, close vor dem ersten Teil)",
         [e.split()[0] for e in after(evs, "auth")][-3:] == ["chip", "tx", "tx"])
    case("chip: Log Zertifikat mit Version, Länge 908, FNV wie unabhängig berechnet",
         f"chip #1 certificate completed (stop 0), clock unchanged, version 05010200, 908 bytes FNV 0x{fnv(cert):x}" in out
         and "send AuthenticationCertificate (0xAA01, 918 bytes)" in out and "chip #1: UNLOCK 0" in out)
    case("chip: ACK des Telefons für 0xAA01 -> nichts", after(evs, "ack26") == [] and "packet psn=0x26 acknowledged" in out)
    case("chip: 0xAA02 mit 19 Byte -> nur ACK, nicht signiert",
         [is_ack(b, 0x26, 0xc4) for b in phone(evs, "chal19")] == [True] and chip_ops(evs, "chal19") == []
         and "(0xAA02, challenge 19 bytes), signature invalid challenge" in out)
    case("chip: 0xAA02 mit 20 Byte -> ACK, Signatur vorgemerkt",
         [is_ack(b, 0x26, 0xc5) for b in phone(evs, "chal")][:1] == [True]
         and "(0xAA02, challenge 20 bytes), signature pending" in out)
    case("chip: Zeit danach löst nichts mehr aus", after(evs, "t100b") == [] and after(evs, "t450b") == [])
    ops = chip_ops(evs, "chal")
    case("chip: nach der Bestätigung des ACK Vorprobe, dann Signaturfolge wie mm-ipod (Challenge-Länge 20, Start, Status, Länge, Signatur)",
         ops_ok(ops, sign_ops))
    ph = pd(evs, "chal")
    case("chip: danach 0xAA03 (PSN 0x27, PAN 0xc5) mit der Signatur genau dieser Challenge",
         len(ph) == 1 and auth_of(ph[0], 0x27, 0xc5, 0xAA03) == sig(chal1))
    case("chip: Signatur wartet auf den rechnenden Chip (attempts > 1), Status 0x10",
         re.search(r"chip step 3 register 0x10: result 0, attempts (\d+)", out) is not None
         and int(re.search(r"chip step 3 register 0x10: result 0, attempts (\d+)", out).group(1)) > 1
         and "chip #2 signature completed (stop 0), clock unchanged, status 0x10, 128 bytes" in out
         and "send AuthenticationResponse (0xAA03, 138 bytes)" in out)
    case("chip: 0xAA05 -> ACK, geloggt", [is_ack(b, 0x27, 0xc6) for b in phone(evs, "ok")] == [True]
         and "AuthenticationSucceeded (0xAA05)" in out)
    case("chip: zweites 0xAA00 derselben Sitzung -> nur ACK, kein zweites Zertifikat",
         [is_ack(b, 0x27, 0xc7) for b in phone(evs, "auth2")] == [True] and phone(evs, "auth2t1000") == []
         and chip_ops(evs, "auth2t1000") == [] and "certificate already pending in this session" in out)
    ph = pd(evs, "chal2")
    case("chip: zweite Challenge -> zweite Signatur (0xAA03, PSN 0x28) passend zur neuen Challenge",
         ops_ok(chip_ops(evs, "chal2"), sign_ops) and len(ph) == 1
         and auth_of(ph[0], 0x28, 0xc8, 0xAA03) == sig(chal2) and after(evs, "chal2t600") == [])
    case("chip: dritte Challenge -> Grenze je Sitzung (SIGN_MAX 2), kein Chipzugriff",
         [is_ack(b, 0x28, 0xc9) for b in phone(evs, "chal3")] == [True] and after(evs, "chal3t1000") == []
         and "signature per-session limit reached" in out)
    case("chip: 0xAA04 -> ACK, geloggt", [is_ack(b, 0x28, 0xca) for b in phone(evs, "fail")] == [True]
         and "AuthenticationFailed (0xAA04)" in out)
    case("chip: Sitzungsende mit Zählern (AA00 2, AA01 1, AA02 4, AA03 2, Authentifizierung abgelehnt)",
         "AA00 2, AA01 1, AA02 4, AA03 2, authentication 2, discarded 0/0/0/0" in out)
    ph = pd(evs, "neu")[-1:]  # davor Erkennung und Link-SYN
    case("chip: neue eigene Sitzung -> Vorgang #4 (Zertifikat), 0xAA01 mit PSN 0x25",
         ops_ok(chip_ops(evs, "neu"), cert_ops) and len(ph) == 1 and auth_of(ph[0], 0x25, 0xc1, 0xAA01) == cert
         and "chip #4 certificate completed" in out)
    case("chip: Lesen nur per SENDRECV, kein SEND aus nur dem Registerbyte (Brücke: EIO)",
         "TEST FAIL" not in out and not any(e.startswith("chip reg") for e in evs))
    logs = "\n".join(l for l in out.splitlines() if l.startswith("WCP_BT"))
    case("chip: Log ohne Zertifikats-, Challenge- oder Signaturbytes",
         not any(x[:8].hex() in logs for x in (cert, cert[400:], chal1, chal2, sig(chal1), sig(chal2))))
    case("chip: alle Pakete mit gültigen Prüfsummen",
         all(link(b) is None or (link(b)["hok"] and link(b)["pok"]) for st in ("auth", "chal", "chal2", "neu")
             for b in phone(evs, st)))

    ok, out = run(exe, "chipohne")
    evs = events(out)
    case("chipohne: 0xAA02 ohne gesendetes Zertifikat -> nur ACK, kein Chipzugriff",
         ok and [is_ack(b, 0x24, 0xc1) for b in phone(evs, "chal")] == [True] and after(evs, "t1000") == []
         and "signature certificate not sent" in out)

    ok, out = run(exe, "chipmehr")
    evs = events(out)
    case("chipmehr: 0xAA00 auf fremder Instanz 1 -> kein Chipzugriff",
         ok and chip_ops(evs, "inst1t1000") == [] and "certificate not on foreign SPP instance" in out)
    n = [sum(1 for e in after(evs, f"s{k}") + after(evs, f"s{k}t1000") if e == "chip lock") for k in range(1, 8)]
    case("chipmehr: sieben eigene Sitzungen -> Vorgänge #1–#6, der siebte nicht (Grenze je Start)",
         n == [1] * 6 + [0] and "chip #6 certificate completed" in out and "chip #7" not in out
         and "certificate per-start limit reached" in out)

    def nothing_sent(evs, sts):
        return all(not any(e.startswith("tx ") and len(e.split("data=")[1]) > 18 for e in after(evs, st)) for st in sts)
    ok, out = run(exe, "chip", chip="keinopen")
    evs = events(out)
    case("chip keinopen: open scheitert -> geloggt, kein devctl, kein 0xAA01, später Challenge ohne Zertifikat",
         ok and "chip #1: open failed" in out
         and not any(e.startswith(("chip lock", "chip read", "chip speed")) for e in evs)
         and nothing_sent(evs, ("auth", "chal")) and "signature certificate not sent" in out)
    ok, out = run(exe, "chip", chip="lockfehl")
    ops = [e for e in events(out) if e.startswith("chip ")]
    case("chip lockfehl: LOCK-Fehler -> keine Übertragung, kein Takt, close, nichts an das Telefon",
         ok and "chip #1 (certificate): LOCK 16" in out and ops[1] == "chip lock -> 16" and ops[2].startswith("chip close")
         and not any(e.startswith(("chip read", "chip speed")) for e in ops) and nothing_sent(events(out), ("auth",)))
    ok, out = run(exe, "chip", chip="nack")
    evs = events(out)
    ops = chip_ops(evs, "auth")
    m = re.search(r"chip step 1 register 0x00: result 5, attempts (\d+), (\d+) ms", out)
    case("chip nack: Vorprobe 20 Versuche, dann genau einmal Takt 50000, Schritt 1 nach 200 Versuchen ab",
         ok and "chip #1: preflight register 0x00 (SENDRECV): result 5, value 0x00, attempts 20" in out
         and ops.count("chip speed 50000") == 1 and ops.index("chip speed 50000") < ops.index("chip unlock")
         and "set bus speed 50000 Hz: 0" in out and m is not None and int(m.group(1)) == 200
         and "chip #1 certificate stopped (stop 1), clock 50000 set" in out and "chip #1: UNLOCK 0" in out
         and "chip step 2" not in out and nothing_sent(evs, ("auth",)))
    tot = re.search(r"chip #1: UNLOCK 0, total (\d+) ms", out)
    case("chip nack: gesamte Sperrzeit unter 3,5 s", tot is not None and int(tot.group(1)) < 3500)
    ok, out = run(exe, "chip", chip="takt")
    evs = events(out)
    ops = chip_ops(evs, "auth")
    ph = pd(evs, "auth")
    case("chip speed: Chip antwortet erst mit 50 kHz -> Vorprobe scheitert, Takt gesetzt, Zertifikat gesendet",
         ok and ops[:3] == ["chip open flags=2", "chip lock", "chip speed 50000"]
         and ops[3:-1] == cert_ops + ["chip unlock"] and len(ph) == 1 and auth_of(ph[0], 0x26, 0xc3, 0xAA01) == cert
         and "chip #1 certificate completed (stop 0), clock 50000 set" in out)
    ph = pd(evs, "chal")
    case("chip speed: Signatur nach gesetztem Takt -> Vorprobe ok, kein zweites Setzen, 0xAA03",
         ops_ok(chip_ops(evs, "chal"), sign_ops) and len(ph) == 1 and auth_of(ph[0], 0x27, 0xc5, 0xAA03) == sig(chal1)
         and "chip #2 signature completed (stop 0), clock unchanged" in out)
    ok, out = run(exe, "chip", chip="taktfehl")
    evs = events(out)
    ops = [e for e in evs if e.startswith("chip ")]
    case("chip speedfehl: SET_BUS_SPEED scheitert -> keine Registerfolge, UNLOCK, close, nichts gesendet",
         ok and "set bus speed 50000 Hz: 22" in out and "chip step" not in out
         and "chip unlock" in ops and ops[-1].startswith("chip close") and "chip #1: UNLOCK 0" in out
         and nothing_sent(evs, ("auth", "chal")))
    ok, out = run(exe, "chip", chip="langsam")
    evs = events(out)
    case("chip langsam: Zertifikat gesendet, Signatur nie fertig -> Abbruch in Schritt 3 nach 200 Versuchen, kein 0xAA03",
         ok and len(pd(evs, "auth")) == 1
         and re.search(r"chip step 3 register 0x10: result 5, attempts 200, 1000 ms", out) is not None
         and "chip #2 signature stopped (stop 1)" in out and "chip #2: UNLOCK 0" in out
         and "chip step 4" not in out and nothing_sent(evs, ("chal",)))
    ok, out = run(exe, "chip", chip="zaeh")
    seq = re.search(r"chip #1 certificate stopped \(stop 1\).*, (\d+) ms", out)
    case("chip zaeh: Gesamtgrenze 3000 ms der Folge greift (höchstens eine Pause darüber), UNLOCK, nichts gesendet",
         ok and seq is not None and 3000 <= int(seq.group(1)) <= 3005 and "UNLOCK 0" in out
         and nothing_sent(events(out), ("auth",)))
    ok, out = run(exe, "chip", chip="zertlang")
    case("chip zertlang: Länge 2000 > 1280 -> stop 2 nach Schritt 2, kein Zertifikat gelesen oder gesendet",
         ok and "stop 2" in out and "2000 bytes FNV 0x0" in out and "chip step 3" not in out
         and nothing_sent(events(out), ("auth",)))
    ok, out = run(exe, "chip", chip="fehlerbit")
    evs = events(out)
    case("chip fehlerbit: Status 0x80 -> stop 3, Signatur nicht gelesen, kein 0xAA03",
         ok and "chip #2 signature stopped (stop 3), clock unchanged, status 0x80" in out
         and "chip step 4" not in out and nothing_sent(evs, ("chal",)))
    ok, out = run(exe, "chip", chip="busy")
    evs = events(out)
    ph = pd(evs, "chal")
    case("chip busy: je drei Fehlversuche -> Vorprobe ok ohne Takt, trotzdem Zertifikat und Signatur",
         ok and "chip #1 certificate completed (stop 0), clock unchanged" in out and f"FNV 0x{fnv(cert):x}" in out
         and "chip speed" not in out and len(ph) == 1 and auth_of(ph[0], 0x27, 0xc5, 0xAA03) == sig(chal1))

    # ---- V7c-1 (Bauvariante -DWCP_V7C=1): 4E01, 4E03 nach 0xAA05; 0x5703 auf 5702 und 4E0E ----
    def ctrl_of(b, psn, pan):
        """Datenpaket (Sitzung 1) -> (Nachrichten-ID, Parameterliste) oder None."""
        k = link(b)
        if not (k and k["exact"] and k["hok"] and k["pok"] and (k["ctrl"], k["psn"], k["pan"], k["sess"]) == (0x40, psn, pan, 1)):
            return None
        m = k["payload"]
        if m[:2] != b"\x40\x40" or int.from_bytes(m[2:4], "big") != len(m):
            return None
        return int.from_bytes(m[4:6], "big"), tlv(m[6:])
    want5703 = (0x5703, [(1, s0("demo-network")), (2, s0("demo-password")), (3, b"\x02"), (4, b"\x01")])
    ok, out = run(exe7c, "ident", chip="keinopen")
    s1 = txs("\n".join("EV " + e for e in after(events(out), "s1")))
    p7 = ident_of(s1[0], 0x25, 0xc1) if len(s1) == 1 else None
    d7 = {p: v for p, v in p7} if p7 else {}
    words = lambda v: [int.from_bytes(v[i:i + 2], "big") for i in range(0, len(v), 2)]
    case("v7c ident: empfangene Nachrichten zusätzlich 4E0E, gesendete unverändert",
         ok and p7 is not None and words(d7[7]) == [0x4E09, 0x4E0A, 0x4E0B, 0x4E0C, 0x4E0D, 0x4E04, 0x5701, 0x5702, 0x4E0E]
         and words(d7[6]) == [0x4E01, 0x4E03, 0x4E05, 0x5700, 0x5703])
    case("v7c ident: WLAN-Komponente mit iAP2-Verbindung (2) und CarPlay (4)",
         p7 is not None and tlv(d7[24]) == [(0, b"\0\x02"), (1, s0("WiFi")), (2, b""), (4, b"")])
    case("v7c ident: keine Zugangsdaten in der 0x1D01", bool(s1) and all(x.encode() not in s1[0] for x in SECRETS))
    ok, out = run(exe7c, "v7c")
    evs = events(out)
    case("v7c: sauberer Lauf", ok)
    case("v7c: WLAN-Angaben vollständig gelesen (security 2, channel 1)",
         "V7c-1, Wi-Fi fields missing 0x0, security 2, channel 1" in out)
    case("v7c: vor 0xAA05 nichts Zusätzliches (nur ACK auf das ACK hin)", after(evs, "ack27") == [])
    ph = phone(evs, "ok")
    case("v7c: 0xAA05 -> ACK, dann 4E01 (Komponente 3 eingeschaltet) mit PSN 0x28",
         len(ph) == 2 and is_ack(ph[0], 0x27, 0xc5)
         and ctrl_of(ph[1], 0x28, 0xc5) == (0x4E01, [(0, tlv_bytes([(0, b"\0\x03"), (1, b"\x01")]))]))
    case("v7c: 4E01 bytegleich mit dem USB-Mitschnitt (Nachricht 21 Byte)",
         len(ph) == 2 and link(ph[1])["payload"] == bytes.fromhex("404000154e01000f00000006000000030005000101"))
    ph = phone(evs, "frage")
    case("v7c: 5702, während 4E01 offen ist -> nur ACK, 0x5703 vorgemerkt",
         len(ph) == 1 and is_ack(ph[0], 0x28, 0xc6) and "(0x5702), AccessoryWiFiConfigurationInformation (0x5703) pending" in out)
    ph = phone(evs, "ack28")
    case("v7c: ACK für 4E01 -> 4E03 (BluetoothTransportComponentIdentifier 3) mit PSN 0x29",
         len(ph) == 1 and ctrl_of(ph[0], 0x29, 0xc6) == (0x4E03, [(0, b"\0\x03")]))
    ph = phone(evs, "ack29")
    case("v7c: ACK für 4E03 -> 0x5703 mit SSID, Passphrase, security 2, channel 1 (PSN 0x2a)",
         len(ph) == 1 and ctrl_of(ph[0], 0x2a, 0xc6) == want5703)
    case("v7c: nach dem ACK der 0x5703 nichts", after(evs, "ack2a") == [])
    case("v7c: 4E0D -> ACK, Wert geloggt", [is_ack(b, 0x2a, 0xc7) for b in phone(evs, "status")] == [True]
         and "DeviceWirelessCarPlayStatus (0x4E0D) value 1" in out)
    ph = phone(evs, "transport")
    case("v7c: 4E0E -> ACK und erneut 0x5703 (PSN 0x2b), Parameter nur mit ID und Länge geloggt",
         len(ph) == 2 and is_ack(ph[0], 0x2a, 0xc8) and ctrl_of(ph[1], 0x2b, 0xc8) == want5703
         and "DeviceTransportIdentifierNotification (0x4E0E), parameter IDs 0000, lengths 000a" in out
         and "02005e778899" not in "\n".join(l for l in out.splitlines() if l.startswith("WCP_BT")))
    ph = phone(evs, "frage2")
    case("v7c: dritte Anforderung -> dritte 0x5703 (PSN 0x2c)", len(ph) == 2 and ctrl_of(ph[1], 0x2c, 0xc9) == want5703)
    case("v7c: vierte Anforderung -> nur ACK, Grenze je Sitzung (WIFI_MAX 3)",
         [is_ack(b, 0x2c, 0xca) for b in phone(evs, "frage3")] == [True] and after(evs, "t3000") == []
         and "(0x5703) per-session limit reached" in out)
    case("v7c: Sitzungsende mit V7c-Zählern",
         "V7c-1: 4E01 1, 4E03 1, 5702 3, 5703 3, 4E0E 1, 4E0D 1 (last 1)" in out)
    logs = "\n".join(l for l in out.splitlines() if l.startswith("WCP_BT"))
    case("v7c: Log ohne SSID, Passphrase oder andere Werte aus der Datei",
         not any(v.lower() in logs.lower() for v in LOG_VALUES))
    allpk = phone(["step alle"] + [e for e in evs if not e.startswith("step ")], "alle")
    case("v7c: alle Pakete vollständig, mit gültigen Prüfsummen (0xAA01 aus zwei Teilen zusammengesetzt)",
         all(link(b) is not None and link(b)["exact"] and link(b)["hok"] and link(b)["pok"] for b in allpk if b[:2] == b"\xff\x5a"))
    for cfgname, mask in (("ohnessid", "0x1"), ("sicherheitfalsch", "0x4"), ("kanalfalsch", "0x8")):
        ok, out = run(exe7c, "v7ckurz", cfg=cfgname)
        evs = events(out)
        case(f"v7c {cfgname}: fehlend {mask}, auf 0xAA05 kein 4E01, auf 5702 kein 0x5703 (nur ACKs)",
             ok and f"Wi-Fi fields missing {mask}," in out
             and [is_ack(b, 0x24, 0xc1) for b in phone(evs, "ok")] == [True]
             and [is_ack(b, 0x24, 0xc2) for b in phone(evs, "frage")] == [True] and after(evs, "t3000") == []
             and "incomplete Wi-Fi configuration" in out)
    ok, out = run(exe7c, "v7ckurz")
    ph = phone(events(out), "ok")
    case("v7ckurz: mit vollständigen Angaben 0xAA05 -> ACK und 4E01", ok and len(ph) == 2
         and ctrl_of(ph[1], 0x25, 0xc1)[0] == 0x4E01)

    # Replay the message order observed after AA05 on the vehicle.
    ok, out = run(exe7c, "v7cecht")
    evs = events(out)

    def only(st, psn, pan):
        return [is_ack(b, psn, pan) for b in phone(evs, st)] == [True]

    ph = pd(evs, "ok")
    case("replay: AA05 sends 4E01", ok and len(ph) == 1 and ctrl_of(ph[0], 0x28, 0xc5)[0] == 0x4E01)
    case("replay: 4E0C is acknowledged while 4E01 is open", only("uuid", 0x28, 0xc6))
    ph = pd(evs, "frage")
    case("replay: 5702 queues 5703 and sends 4E03", len(ph) == 1 and
         ctrl_of(ph[0], 0x29, 0xc7) == (0x4E03, [(0, b"\x00\x03")]))
    case("replay: 4E0B is acknowledged while 4E03 is open", only("zeit", 0x29, 0xc8))
    ph = pd(evs, "sprache")
    case("replay: 4E0A releases the Wi-Fi configuration reply", len(ph) == 1 and
         ctrl_of(ph[0], 0x2a, 0xc9) == want5703)
    case("replay: 4E0D and 4E09 are acknowledged", only("status", 0x2a, 0xca) and
         only("name", 0x2a, 0xcb))
    ph = pd(evs, "frage2")
    case("replay: second 5702 gets second 5703", len(ph) == 1 and
         ctrl_of(ph[0], 0x2b, 0xcc) == want5703)
    case("replay: send queue drains without radio rejection", after(evs, "ack2b") == [] and
         after(evs, "t3000") == [] and "EV module rejected (" not in out and
         "V7c-1: 4E01 1, 4E03 1, 5702 2, 5703 2, 4E0E 0, 4E0D 1 (last 1)" in out)
    logs = "\n".join(l for l in out.splitlines() if l.startswith("WCP_BT"))
    case("replay: no Wi-Fi credentials in logs", not any(x in logs for x in SECRETS))

    ok, out = run(exe, "trennenohne")
    case("trennenohne: ohne SPP-Sitzung 0x23 unverändert", ok and after(events(out), "trennen") == ["disconnect fn=0x23 inst=0"])

    print(f"\n{count[0] - len(fails)}/{count[0]} checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
