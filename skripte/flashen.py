# Spielt EMUI 9.1.0.380 ueber den Werks-Loader (nur im RAM) auf das P20 EML-L29. Drei Betriebsarten:
#   vorbereiten  ohne Telefon: Partitionen aus dem Paket holen, pruefen, Plan schreiben
#   schreiben    mit Telefon: fehlende Sicherungsteile lesen, Aufteilung pruefen, nach Eingabe von FLASHEN schreiben
#   zurueck      mit Telefon: die Vollsicherung (EMUI 12) wieder einspielen, nach Eingabe von ZURUECK
# Nach jedem Schreiben wird zurueckgelesen. Ein Abbruch ist wiederholbar: beim naechsten Lauf geht es an der Stelle weiter.
import datetime, glob, hashlib, json, os, re, shutil, struct, sys, time, zipfile

HIER = os.path.dirname(os.path.abspath(__file__))
TEILE = os.path.join(HIER, "firmware", "teile"); PLAN = os.path.join(TEILE, "plan.json"); STAND = os.path.join(HIER, "flash_stand.json")
PAKETE = ("dload/update_sd.zip", "dload/EML-L29_hw_eu/update_sd_EML-L29_hw_eu.zip")      # das zweite ersetzt gleichnamige Teile des ersten
LOG = os.path.join(HIER, "flashen.txt")
MAGIC, SPARSE, ZERT = b"\x55\xaa\x5a\xa5", 0xED26FF3A, b"\x58\xf3\x91\xe2"
STUECK, LESE, BS, LEER = 192 << 20, 0x200000, 4096, bytes(0x200000)                 # Loader nimmt hoechstens 450 MB auf einmal
NAMEN = {"hisiufs_gpt": "ptable", "erecovery_ramdis": "erecovery_ramdisk"}
AUSLASSEN = {"sha256rsa", "crc", "curver", "verlist", "package_type", "ufsfw"}            # Beschreibungen und Firmware des Speicherchips
# Reihenfolge: erst die Aufteilung, Bootkette ganz zum Schluss. Solange xloader alt ist, startet das Telefon nicht halbfertig.
FOLGE = """ptable system vendor product odm cust preas preavs cache patch eng_system eng_vendor version preload userdata
 modem_fw modemnvm_update modemnvm_cust hisee_img hisee_fs isp_firmware fw_hifi fw_lpm3 sensorhub hdcp vector
 recovery_ramdisk recovery_vendor recovery_vbmeta erecovery_kernel erecovery_ramdisk erecovery_vendor erecovery_vbmeta
 kernel dts dto vbmeta hhee teeos trustfirmware fastboot xloader""".split()
SIGNIERT = set("fastboot teeos fw_lpm3 trustfirmware kernel erecovery_kernel vbmeta recovery_vbmeta erecovery_vbmeta sensorhub fw_hifi dts isp_firmware modem_fw vector hhee hdcp dto".split())
# Geraeteeigene Daten. Werden nie geschrieben und muessen in alter und neuer Aufteilung an derselben Stelle liegen.
TABU = """vrl vrl_backup modem_secure nvme certification oeminfo secure_storage modem_om modemnvm_factory modemnvm_backup modemnvm_img modemnvm_system
 hisee_encos veritykey ddr_para reserved2 splash2 bootfail_info misc dfx rrecord""".split()


class Stopp(Exception): pass


def note(t=""):
    print(t, flush=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(str(t) + "\n")


def ohne_a(n): return n[:-2] if n.endswith("_a") else n


# ---------------------------------------------------------------- Partitionstabellen
def eintraege(block):
    """Eintraege eines LU-Blocks (0x4400 Byte: MBR, Kopf ab 0x200, Eintraege ab 0x400)."""
    if block[0x200:0x208] != b"EFI PART": raise Stopp("Partitionstabelle nicht erkannt")
    r = {}
    for i in range(128):
        e = block[0x400 + 128 * i:0x480 + 128 * i]
        if e[:16].strip(b"\0"):
            a, b = struct.unpack_from("<QQ", e, 32)
            r[e[56:128].decode("utf-16le", "replace").split("\0")[0]] = (a * BS, (b - a + 1) * BS)
    return r


def lu_block(paket, lu): return paket[0x20000 + lu * 0x4400:0x20000 + (lu + 1) * 0x4400]


def von_platte(d): return bytes(d[:0x200]) + bytes(d[0x1000:0x1200]) + bytes(d[0x2000:0x6000])


def als_paket(lu2, lu3):
    d = bytearray(200704); d[0x20000 + 2 * 0x4400:0x20000 + 3 * 0x4400] = von_platte(lu2); d[0x20000 + 3 * 0x4400:0x20000 + 4 * 0x4400] = von_platte(lu3)
    return bytes(d)


# ---------------------------------------------------------------- Abbilder
def ist_sparse(kopf): return len(kopf) >= 28 and struct.unpack_from("<I", kopf)[0] == SPARSE


def ist_signiert(kopf): return len(kopf) >= 0x1000 and all(kopf[o:o + 4] == ZERT for o in (0x80, 0x34C, 0x618))


def abschnitte(pfad):
    """(Art, Zielblock, Bloecke, Dateistelle oder Fuellwert) eines Abbilds. Art: roh, fuell, frei."""
    n = os.path.getsize(pfad)
    with open(pfad, "rb") as f:
        k = f.read(28)
        if not ist_sparse(k):
            yield "roh", 0, (n + BS - 1) // BS, 0; return
        _, ma, _, fh, ch, bs, ges, anz, _ = struct.unpack("<IHHHHIIII", k)
        if (ma, fh, ch, bs) != (1, 28, 12, BS): raise Stopp("Sparse-Kopf passt nicht zum Loader: " + pfad)
        p = 28; z = 0
        for _ in range(anz):
            f.seek(p); t, _, bl, gr = struct.unpack("<HHII", f.read(12))
            if t == 0xCAC1:
                if gr != 12 + bl * BS: raise Stopp("Sparse-Abschnitt beschaedigt: " + pfad)
                yield "roh", z, bl, p + 12
            elif t == 0xCAC2: yield "fuell", z, bl, f.read(4)
            elif t == 0xCAC3: yield "frei", z, bl, None
            elif t == 0xCAC4: bl = 0
            else: raise Stopp("Sparse-Abschnitt unbekannt: " + pfad)
            z += bl; p += gr
        if z != ges or p != n: raise Stopp("Sparse-Datei unvollstaendig: " + pfad)


def bloecke(pfad): return max(z + b for _, z, b, _ in abschnitte(pfad))


def sendungen(pfad, laenge):
    """Teilt ein grosses Abbild in Sparse-Haeppchen. Keines darf groesser sein als die Partition, sonst lehnt der Loader ab."""
    stueck = min(STUECK, laenge // 2); ges = bloecke(pfad); teil = []; platz = 28 + 12
    def packe(teil):
        out = [b""]; anz = 0; z = 0
        for art, wo, bl, d in teil:
            if wo > z: out.append(struct.pack("<HHII", 0xCAC3, 0, wo - z, 12)); anz += 1
            if art == "roh": out += [struct.pack("<HHII", 0xCAC1, 0, bl, 12 + bl * BS), d]
            else: out += [struct.pack("<HHII", 0xCAC2, 0, bl, 16), d]
            anz += 1; z = wo + bl
        if z < ges: out.append(struct.pack("<HHII", 0xCAC3, 0, ges - z, 12)); anz += 1
        out[0] = struct.pack("<IHHHHIIII", SPARSE, 1, 0, 28, 12, BS, ges, anz, 0)
        return b"".join(out)
    with open(pfad, "rb") as f:
        for art, wo, bl, x in abschnitte(pfad):
            if art == "frei": continue
            if art == "fuell": teil.append((art, wo, bl, x)); platz += 28; continue
            while bl:
                if stueck - platz < BS + 24: yield packe(teil); teil = []; platz = 40
                n = min(bl, (stueck - platz - 24) // BS, 512); f.seek(x); d = f.read(n * BS); d += b"\0" * (n * BS - len(d))
                if d == LEER[:len(d)]: teil.append(("fuell", wo, n, b"\0" * 4)); platz += 28      # leere Bereiche nicht uebertragen
                else: teil.append(("roh", wo, n, d)); platz += 24 + n * BS
                wo += n; bl -= n; x += n * BS
    if teil: yield packe(teil)


# ---------------------------------------------------------------- 1) vorbereiten
def app_teile(strom):
    while True:
        m = strom.read(4)
        if len(m) < 4: return
        if m != MAGIC: continue
        k = strom.read(94); kopf, _, _, _, n = struct.unpack("<II8sII", k[:24]); typ = k[56:72].split(b"\0")[0].decode("ascii").strip().lower()
        strom.read(kopf - 98); yield NAMEN.get(typ, typ), n
        rest = -(kopf + n) % 4
        if rest: strom.read(rest)


def vorbereiten():
    wurzel = os.path.join(HIER, "firmware", "paket"); os.makedirs(TEILE, exist_ok=True); plan = {}
    if shutil.disk_usage(TEILE).free < 12e9: raise Stopp("Es sollten mindestens 12 GB auf der Festplatte frei sein.")
    for nr, p in enumerate(PAKETE, 1):
        with zipfile.ZipFile(os.path.join(wurzel, *p.split("/"))) as z:
            app = next(i for i in z.infolist() if i.filename.upper().endswith(".APP")); note("== %s ==" % app.filename)
            with z.open(app) as s:
                for name, n in app_teile(s):
                    ziel = None if name in AUSLASSEN else os.path.join(TEILE, name + ".img"); h = hashlib.sha256(); rest = n
                    aus = open(ziel, "wb") if ziel else None
                    try:
                        while rest:
                            d = s.read(min(rest, 1 << 20))
                            if not d: raise Stopp("Paket abgeschnitten bei " + name)
                            rest -= len(d); h.update(d); aus and aus.write(d)
                    finally: aus and aus.close()
                    if ziel: plan[name] = {"groesse": n, "sha256": h.hexdigest(), "paket": nr}
    fremd = set(plan) ^ set(FOLGE)
    if fremd: raise Stopp("Teile passen nicht zum Plan: " + " ".join(sorted(fremd)))
    with open(os.path.join(TEILE, "ptable.img"), "rb") as f: gpt = f.read()
    t3 = eintraege(lu_block(gpt, 3)); t2 = eintraege(lu_block(gpt, 2)); note("Neue Aufteilung: %d + %d Partitionen" % (len(t2), len(t3)))
    fehlt = [n for n in TABU if n not in t3]
    if fehlt: raise Stopp("In der neuen Aufteilung fehlt: " + " ".join(fehlt))
    for n in FOLGE:
        e = plan[n]; pfad = os.path.join(TEILE, n + ".img")
        if n == "ptable": e.update(art="tabelle"); continue
        platz = (0, 0x40000) if n == "xloader" else t3.get(n + "_a") or t3.get(n)
        if not platz: raise Stopp("Kein Platz vorgesehen fuer " + n)
        with open(pfad, "rb") as f: k = f.read(0x1000); inhalt = f.read() if n in SIGNIERT else b""
        if n in SIGNIERT:
            gr = struct.unpack_from("<I", k, 0x87C)[0] * 4
            if not ist_signiert(k): raise Stopp("Signaturkopf fehlt bei " + n)
            if hashlib.sha256(inhalt[:gr]).digest() != k[0x74C:0x76C]: raise Stopp("Inhalt passt nicht zur Signatur: " + n)
            e.update(art="signiert", belegt=len(inhalt))
        elif ist_sparse(k): e.update(art="sparse", belegt=bloecke(pfad) * BS)
        else:
            e.update(art="roh", belegt=e["groesse"])
            if ist_signiert(k) and n != "xloader": note("  Hinweis: %s traegt einen Signaturkopf, der Loader schreibt ihn unveraendert mit" % n)
        e.update(start=platz[0], laenge=platz[1])
        if e["belegt"] > platz[1]: raise Stopp("%s ist zu gross: %d > %d" % (n, e["belegt"], platz[1]))
        note("  %-18s %-8s %12d Byte, belegt %12d von %12d ab %#x" % (n, e["art"], e["groesse"], e["belegt"], platz[1], platz[0]))
    with open(PLAN, "w", encoding="utf-8") as f: json.dump(plan, f, indent=1)
    letzte = sicherung(False)
    if letzte and os.path.exists(os.path.join(HIER, "sicherung.txt")) and not os.path.exists(os.path.join(letzte, "sicherung.txt")):
        shutil.copy(os.path.join(HIER, "sicherung.txt"), letzte)
    if letzte: pruefe_sicherung(letzte)
    note("VORBEREITUNG FERTIG")


# ---------------------------------------------------------------- Sicherung
def sicherung(muss=True):
    d = [x for x in sorted(glob.glob(os.path.join(HIER, "backups", "voll_*"))) if os.path.exists(os.path.join(x, "super.img"))]
    if muss and not d: raise Stopp("Keine Vollsicherung gefunden")
    return d[-1] if d else None


def pruefe_sicherung(ordner):
    """Rechnet die Signatur-Pruefsummen der gesicherten Bootteile nach."""
    with open(os.path.join(ordner, "vrl.img"), "rb") as f: vrl = f.read()
    gut = schlecht = 0; plaetze = dict(zip(range(0x1C, 0x38), """fw_lpm3 - hdcp - hhee - fastboot vector - isp_firmware fw_hifi teeos sensorhub erecovery_kernel - - kernel - - -
 dts dto trustfirmware modem_fw - recovery_vbmeta erecovery_vbmeta vbmeta""".split()))
    for i, n in plaetze.items():
        k = vrl[i * BS:(i + 1) * BS]
        if n == "-" or not ist_signiert(k): continue
        gr = struct.unpack_from("<I", k, 0x87C)[0] * 4; ok = False
        for datei in (n, n + "_a"):
            p = os.path.join(ordner, datei + ".img")
            if os.path.exists(p):
                with open(p, "rb") as f: ok = ok or hashlib.sha256(f.read(gr)).digest() == k[0x74C:0x76C]
        gut += ok; schlecht += not ok
        if not ok: note("  Sicherung von %s passt nicht zu ihrer Signatur" % n)
    note("Sicherung %s: %d signierte Teile nachgerechnet und in Ordnung, %d nicht" % (os.path.basename(ordner), gut, schlecht))
    if schlecht: raise Stopp("Sicherung ist nicht in Ordnung")


# ---------------------------------------------------------------- Telefon
class Telefon:
    def __init__(self, fb): self.fb = fb

    def befehl(self, c, t=20000, erwartet=b"OKAY"):
        self.fb.ep_out.write(c.encode(), timeout=t); r = b"INFO"
        while r[:4] == b"INFO": r = bytes(self.fb.ep_in.read(4096, timeout=t))      # Zwischenmeldungen, zum Beispiel bei userdata
        if r[:4] != erwartet: raise Stopp("%s: Antwort %r" % (c, r.rstrip(b"\0")))
        return r[4:].replace(b"\0", b"").decode("latin-1").strip()

    def ort(self, n):
        a, b = self.befehl("getvar:storage:" + n).split(":")[:2]; return int(a, 16), int(b, 16)

    def lies(self, n, von, menge):
        """Liest ab Partitionsanfang + von. Der Loader merkt sich die Partition der letzten Ortsabfrage."""
        s, _ = self.ort(n); p = 0
        while p < menge:
            m = min(LESE, menge - p); d = self.fb._bulk_read("upload_storage:%x:%x" % (s + von + p, m), m, 20000)
            if len(d) != m: raise Stopp("Lesen von %s abgebrochen" % n)
            yield d; p += m

    def schreib(self, n, d):
        self.befehl("download:%08x" % len(d), erwartet=b"DATA")
        for i in range(0, len(d), 1 << 20): self.fb.ep_out.write(d[i:i + (1 << 20)], timeout=30000)
        r = bytes(self.fb.ep_in.read(4096, timeout=60000))
        if r[:4] != b"OKAY": raise Stopp("Uebertragung von %s: %r" % (n, r.rstrip(b"\0")))
        self.befehl("flash:" + n, 300000)


def vergleiche(tel, n, pfad, ab):
    """Liest zurueck, was ins Telefon geschrieben wurde. ab = 0x1000 bei signierten Teilen, der Kopf liegt dort in vrl."""
    summe = 0
    with open(pfad, "rb") as f:
        for art, wo, bl, x in abschnitte(pfad):
            if art == "frei": continue
            if art == "fuell":
                for d in tel.lies(n, wo * BS, bl * BS):
                    if d != x * (len(d) // 4): raise Stopp("%s: zurueckgelesene Daten weichen ab (Fuellbereich)" % n)
            else:
                menge = min(bl * BS, os.path.getsize(pfad) - x) - ab; auf = -(-menge // BS) * BS; f.seek(x + ab)
                for d in tel.lies(n, wo * BS, auf):
                    s = f.read(len(d))
                    if d[:len(s)] != s: raise Stopp("%s: zurueckgelesene Daten weichen ab" % n)
            summe += bl * BS
    return summe


def einspielen(tel, n, pfad, art, soll):
    """Ort pruefen, schreiben, zurueckgelesen vergleichen."""
    t = time.time()
    for versuch in (1, 2):
        ist = tel.ort(n)
        if ist[0] != soll[0] or (n != "userdata" and ist[1] != soll[1]): raise Stopp("%s laege bei %#x+%#x statt %#x+%#x. Es wurde nichts davon geschrieben." % (n, *ist, *soll))
        try:
            if art == "sparse": tel.befehl("getvar:max-download-size")     # der Loader leert daraufhin die Partition vor dem ersten Haeppchen
            if art != "sparse" and os.path.getsize(pfad) > soll[1]: raise Stopp(n + ": Abbild groesser als die Partition")
            if os.path.getsize(pfad) <= min(STUECK, soll[1]):
                with open(pfad, "rb") as f: tel.schreib(n, f.read())
            elif art == "signiert": raise Stopp(n + ": signiertes Abbild zu gross fuer eine Uebertragung")
            else:
                if art != "sparse": tel.befehl("getvar:max-download-size")
                for d in sendungen(pfad, soll[1]): tel.schreib(n, d)
            m = vergleiche(tel, n, pfad, 0x1000 if art == "signiert" else 0); break
        except Stopp as e:
            if versuch == 2: raise
            note("  %s: %s. Zweiter Versuch." % (n, e))
    note("  %-18s geschrieben und zurueckgelesen, %11d Byte, %3.0f s" % (n, m, time.time() - t))


def koepfe_pruefen(tel, soll):
    """soll: Name -> Signaturkopf. Alle muessen in vrl und vrl_backup stehen."""
    for v in ("vrl", "vrl_backup"):
        d = b"".join(tel.lies(v, 0, 0x80000)); da = {d[i:i + BS] for i in range(0, len(d), BS)}
        fehlt = [n for n, k in soll.items() if k not in da]
        if fehlt: raise Stopp("Signaturkoepfe fehlen in %s: %s" % (v, " ".join(fehlt)))
    note("  Signaturkoepfe vollstaendig: %d" % len(soll))


def stand(neu=None):
    if neu is not None:
        with open(STAND + ".neu", "w", encoding="utf-8") as f: json.dump(neu, f)
        os.replace(STAND + ".neu", STAND); return neu
    try:
        with open(STAND, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}


def ergaenze(tel, ordner):
    """Holt die drei Teile nach, die der ersten Sicherung fehlen. Ueberschreibt nichts."""
    for n, menge in (("ptable", 0x80000), ("ptable_lu3", 0x80000), ("frp", 0x80000), ("xloader_b", 0x40000)):
        p = os.path.join(ordner, n + ".img")
        if os.path.exists(p): continue
        d = b"".join(tel.lies(n, 0, menge))
        with open(p + ".neu", "wb") as f: f.write(d)
        os.replace(p + ".neu", p); note("  Sicherung ergaenzt: %s" % n)
    with open(os.path.join(ordner, "ptable_lu3.img"), "rb") as f: alt = f.read()
    return eintraege(von_platte(alt))


def frage(wort, text):
    note(text); note("Zum Starten %s eintippen und Enter. Alles andere bricht ab, ohne etwas zu schreiben." % wort)
    if input("> ").strip() != wort: raise Stopp("Abgebrochen, es wurde nichts geschrieben.")


def schreiben(tel):
    with open(PLAN, encoding="utf-8") as f: plan = json.load(f)
    ordner = sicherung(); note("Sicherung: " + ordner); alt = ergaenze(tel, ordner)
    note("  Aufteilung in der Sicherung: %d Partitionen, super: %s" % (len(alt), "ja" if "super" in alt else "nein"))
    if "super" not in alt: raise Stopp("Die gesicherte Aufteilung ist nicht die von EMUI 12")
    pt = os.path.join(TEILE, "ptable.img")
    with open(pt, "rb") as f: gpt = f.read()
    neu = eintraege(lu_block(gpt, 3)); kurz = {ohne_a(n): v for n, v in alt.items()}
    versetzt = [n for n in TABU if kurz.get(n) != neu[n]]
    if versetzt: raise Stopp("Geraeteeigene Bereiche laegen woanders: " + " ".join(versetzt))
    note("  Geraeteeigene Bereiche liegen in beiden Aufteilungen gleich: %d" % len(TABU))
    print("Pruefsummen der Abbilder werden gerechnet...", flush=True)
    for n in FOLGE:
        h = hashlib.sha256()
        with open(os.path.join(TEILE, n + ".img"), "rb") as f:
            for d in iter(lambda: f.read(1 << 22), b""): h.update(d)
        if h.hexdigest() != plan[n]["sha256"]: raise Stopp("Abbild veraendert: " + n)
    note("  Abbilder unveraendert: %d" % len(FOLGE))
    st = stand(); fertig = st.get("fertig", []) if st.get("ziel") == "9.1" else []
    if fertig and {k: v for k, v in eintraege(von_platte(b"".join(tel.lies("ptable_lu3", 0, 0x80000)))).items() if k != "userdata"} != {k: v for k, v in neu.items() if k != "userdata"}:
        note("  Der gemerkte Stand passt nicht zum Telefon, es geht von vorn los."); fertig = []
    offen = [n for n in FOLGE if n not in fertig]
    note("Schon fertig: %d, offen: %d" % (len(fertig), len(offen)))
    frage("FLASHEN", "Ab jetzt wird geschrieben. Alle Daten auf dem Telefon sind danach weg. USB-Kabel bis zum Ende nicht beruehren.")
    for n in offen:
        pfad = os.path.join(TEILE, n + ".img"); e = plan[n]
        if n == "ptable":
            stand({"ziel": "9.1", "fertig": []}); tel.schreib("ptable", gpt); tel.ort("nvme")
            jetzt = eintraege(von_platte(b"".join(tel.lies("ptable_lu3", 0, 0x80000)))); klein = eintraege(von_platte(b"".join(tel.lies("ptable", 0, 0x80000))))
            if {k: v for k, v in jetzt.items() if k != "userdata"} != {k: v for k, v in neu.items() if k != "userdata"} or klein != eintraege(lu_block(gpt, 2)): raise Stopp("Partitionstabelle steht nicht wie erwartet im Telefon")
            if jetzt["userdata"][0] != neu["userdata"][0] or jetzt["userdata"][1] < 32 << 30: raise Stopp("Datenbereich falsch angelegt")
            note("  Partitionstabelle geschrieben und zurueckgelesen, Datenbereich %.0f GB" % (jetzt["userdata"][1] / 1e9))
        else: einspielen(tel, n, pfad, "klein" if n == "xloader" else e["art"], (e["start"], e["laenge"]))
        fertig.append(n); stand({"ziel": "9.1", "fertig": fertig})
    koepfe = {}
    for n in FOLGE:
        if n in SIGNIERT:
            with open(os.path.join(TEILE, n + ".img"), "rb") as f: koepfe[n] = f.read(BS)
    koepfe_pruefen(tel, koepfe); note("FLASHEN FERTIG")


def stuecke_fuer(wo, a, l, n):
    """Welche gesicherten Dateien decken den Bereich a..a+l ab? Liste (Datei, Stelle, Laenge)."""
    genau = [d for s, g, d in wo if (s, g) == (a, l)]
    if genau: return [(genau[0], 0, l)]
    r = []; p = a
    while p < a + l:
        s, g, d = max(((s, g, d) for s, g, d in wo if s <= p < s + g), key=lambda x: x[0] + x[1], default=(0, 0, None))
        if not d: raise Stopp("Keine Sicherung fuer %s ab %#x" % (n, p))
        m = min(a + l, s + g) - p; r.append((d, p - s, m)); p += m
    return r


def zurueck(tel):
    ordner = sicherung(); note("Sicherung: " + ordner); pruefe_sicherung(ordner); p3 = os.path.join(ordner, "ptable_lu3.img")
    if not os.path.exists(p3): raise Stopp("In der Sicherung fehlt die Haupttabelle")
    with open(p3, "rb") as f: lu3 = f.read()
    with open(os.path.join(ordner, "ptable.img"), "rb") as f: lu2 = f.read()
    with open(os.path.join(ordner, "sicherung.txt"), encoding="utf-8-sig") as f: prot = f.read()
    tab = eintraege(von_platte(lu3)); wo = []
    for m in re.finditer(r"^\s+\d+/\d+\s+(\S+)\s+ab\s+0x([0-9a-f]+)\s+(\d+)\s", prot, re.M):
        if m[1] not in ("xloader_a", "ptable", "frp", "persist", "reserved1"): wo.append((int(m[2], 16), int(m[3]), m[1]))     # die liegen in anderen Speicherteilen
    auftrag = []
    for n, o in tab.items():
        if n in TABU or n == "userdata": continue
        auftrag.append((ohne_a(n), stuecke_fuer(wo, *o, n), o))
    rang = {n: i for i, n in enumerate(FOLGE)}; auftrag.sort(key=lambda a: rang.get(a[0], 0))
    with open(os.path.join(ordner, "vrl.img"), "rb") as f: vrl = f.read()
    kopf = {}
    for i in range(0, len(vrl), BS):
        k = vrl[i:i + BS]
        if ist_signiert(k): kopf.setdefault((k[0x1C:0x3C].split(b"\0")[0].decode(), struct.unpack_from("<I", k, 0x87C)[0] * 4, k[0x74C:0x76C]), k)
    st = stand(); fertig = st.get("fertig", []) if st.get("ziel") == "12" else []
    frage("ZURUECK", "Die Sicherung von EMUI 12 wird wieder eingespielt (%d Teile, schon fertig: %d). Persoenliche Daten sind danach weg." % (len(auftrag) + 2, len(fertig)))
    if "ptable" not in fertig:
        tel.schreib("ptable", als_paket(lu2, lu3)); tel.ort("nvme"); jetzt = eintraege(von_platte(b"".join(tel.lies("ptable_lu3", 0, 0x80000))))
        if jetzt != tab: raise Stopp("Partitionstabelle steht nicht wie erwartet im Telefon")
        fertig = ["ptable"]; stand({"ziel": "12", "fertig": fertig}); note("  Partitionstabelle wiederhergestellt")
    zw = os.path.join(ordner, "_zusammengesetzt.img"); alle = {}
    for n, st_, o in auftrag + [("xloader", [("xloader_a", 0, 0x40000)], (0, 0x40000))]:
        quelle = os.path.join(ordner, st_[0][0] + ".img"); art = "roh"
        if len(st_) > 1 or st_[0][1] or os.path.getsize(quelle) != st_[0][2]:       # aus anders benannten Sicherungen zusammensetzen
            with open(zw + ".teil", "wb") as f:
                for d, von, m in st_:
                    with open(os.path.join(ordner, d + ".img"), "rb") as g:
                        g.seek(von)
                        while m: b = g.read(min(m, 1 << 22)); f.write(b); m -= len(b) or m
            quelle = zw + ".teil"
        if n in SIGNIERT:                                             # Kopf und Inhalt liegen im Telefon getrennt, der Loader erwartet sie zusammen
            with open(quelle, "rb") as f: inhalt = f.read()
            k = next((k for (_, gr, h), k in kopf.items() if hashlib.sha256(inhalt[:gr]).digest() == h), None)
            if not k: raise Stopp("Kein passender Signaturkopf fuer " + n)
            gr = struct.unpack_from("<I", k, 0x87C)[0] * 4; alle[n] = k
            with open(zw, "wb") as f: f.write(k + inhalt[:gr])
            quelle, art = zw, "signiert"
        elif n == "xloader": art = "klein"
        if n in fertig: continue
        einspielen(tel, n, quelle, art, o); fertig.append(n); stand({"ziel": "12", "fertig": fertig})
    for p in (zw, zw + ".teil"):
        if os.path.exists(p): os.remove(p)
    koepfe_pruefen(tel, alle); note("ZURUECK FERTIG")


def main():
    was = sys.argv[1] if len(sys.argv) > 1 else ""
    if was not in ("vorbereiten", "schreiben", "zurueck"): print("vorbereiten | schreiben | zurueck"); return 2
    if was == "vorbereiten": open(LOG, "w", encoding="utf-8").close()
    note("Start %s %s" % (was, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    try:
        if was == "vorbereiten": vorbereiten()
        else:
            import sichern; sichern.LOG = LOG
            tel = Telefon(sichern.lade_loader()); (schreiben if was == "schreiben" else zurueck)(tel)
        return 0
    except Stopp as e: note("STOPP: %s" % e)
    except Exception as e: note("ABBRUCH: %s: %s" % (type(e).__name__, e))
    return 1


if __name__ == "__main__": sys.exit(main())
