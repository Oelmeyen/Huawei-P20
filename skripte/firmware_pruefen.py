# Prueft ein Huawei-Firmwarepaket (ZIP oder RAR). Spricht nicht mit dem Telefon, flasht nichts, startet nichts aus dem Paket.
import datetime, hashlib, io, os, re, shutil, struct, subprocess, sys, time, zipfile

MAGIC = b"\x55\xaa\x5a\xa5"
MUSTER = re.compile(r"EML.*9\.1\.0\.\d+.*C432", re.I)
MD5_BEKANNT = {"7933b3b4ef887d8901d7465c3c85e0c3": "EML-L29 9.1.0.380 C432, androidfilehost.com fid 10620683726822057432",
               "a3b02c3d83dcdff14138028c7e592b3a": "EML-L09 9.1.0.387 C432, androidfilehost.com fid 14655340768118477881"}
# Vom Anbieter oeffentlich genannt: https://ministryofsolutions.com/huawei-eml-l29-emui-9-1-firmware-380/ (ganze Zeile mit Leerzeichen)
PASSWOERTER = ["EMLEU https://ministryofsolutions.com", "EMLEU", "https://ministryofsolutions.com", "ministryofsolutions.com", "EMLEU ministryofsolutions.com"]
SIEBENZIP = [r"C:\Program Files\7-Zip\7z.exe", r"C:\Program Files (x86)\7-Zip\7z.exe"]
KLEIN = 256 * 1024                               # Partitionen bis zu dieser Groesse als Text ansehen
SICHERN = {"XLOADER", "FASTBOOT", "UCE", "VBMETA", "HISIUFS_GPT", "TRUSTFIRMWARE", "SHA256RSA", "CRC", "PTABLE"}
HIER = os.path.dirname(os.path.abspath(__file__))
ZIEL = os.path.join(HIER, "firmware")
LOG = os.path.join(HIER, "firmware.txt")


def note(t=""):
    print(t, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(str(t) + "\n")


def gb(n):
    return "%.2f GB" % (n / 1e9) if n >= 1e8 else "%.1f KB" % (n / 1024)


class Fenster(io.RawIOBase):
    """Ausschnitt einer Datei als eigene Datei, damit gespeicherte innere ZIPs nicht entpackt werden muessen."""
    def __init__(self, pfad, start, laenge):
        self.f = open(pfad, "rb"); self.start = start; self.laenge = laenge; self.pos = 0
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, o, w=0):
        self.pos = max(0, o if w == 0 else self.pos + o if w == 1 else self.laenge + o)
        return self.pos
    def readinto(self, b):
        n = min(len(b), max(0, self.laenge - self.pos))
        self.f.seek(self.start + self.pos)
        d = self.f.read(n); b[:len(d)] = d; self.pos += len(d)
        return len(d)


def datenstart(pfad, info):
    with open(pfad, "rb") as f:
        f.seek(info.header_offset); h = f.read(30)
    if h[:4] != b"PK\x03\x04":
        raise ValueError("lokaler ZIP-Kopf fehlt")
    n, e = struct.unpack("<HH", h[26:30])
    return info.header_offset + 30 + n + e


def suchorte():
    """Projektordner und Downloads-Ordner des Benutzers."""
    return [o for o in dict.fromkeys(os.path.abspath(x) for x in (os.path.dirname(HIER), os.path.join(os.path.expanduser("~"), "Downloads"))) if os.path.isdir(o)]


def finde():
    if len(sys.argv) > 1:
        return sys.argv[1]
    ende = time.time() + 6 * 3600; gemeldet = False
    while True:
        namen = [(o, n) for o in suchorte() for n in os.listdir(o)]
        fertig = [(o, n) for o, n in namen if MUSTER.search(n) and n.lower().endswith((".zip", ".rar"))]
        laeuft = [n for _, n in namen if n.lower().endswith((".crdownload", ".part", ".tmp", ".opdownload"))]
        for o, n in fertig:
            p = os.path.join(o, n); a = os.path.getsize(p); time.sleep(5)
            if a > 1e9 and a == os.path.getsize(p) and not [x for x in laeuft if MUSTER.search(x)]:
                return p
        if time.time() > ende:
            return None
        if not gemeldet:
            print("Warte auf den Download der EMUI-9.1-Firmware im Downloads-Ordner oder im Projektordner. Fenster offen lassen.", flush=True); gemeldet = True
        time.sleep(10)


def texte(d):
    t = re.findall(rb"[\x20-\x7e]{4,}", d)
    return [x.decode() for x in t]


def lies_app(strom, groesse, vorsatz):
    """Laeuft einmal vorwaerts durch eine UPDATE.APP und listet alle Pakete."""
    pos = 0; liste = []; t0 = time.time(); letzte = 0
    def lies(n):
        nonlocal pos
        d = strom.read(n); pos += len(d); return d
    while True:
        m = lies(4)
        if len(m) < 4: break
        if m != MAGIC: continue
        k = lies(94)
        if len(k) < 94: note("  FEHLER: Kopf abgeschnitten"); break
        kopf, _, hw, _, laenge = struct.unpack("<II8sII", k[:24])
        s = lambda a, b: k[a:b].split(b"\0")[0].decode("ascii", "replace").strip()
        datum, zeit, typ = s(24, 40), s(40, 56), s(56, 72)
        if kopf < 98: note("  FEHLER: Kopfgroesse %d unplausibel" % kopf); break
        lies(kopf - 98)
        klein = laenge <= KLEIN; behalten = klein or typ.upper() in SICHERN
        rest = laenge; puffer = bytearray(); h = hashlib.sha256()
        while rest:
            d = lies(min(rest, 1 << 20))
            if not d: break
            rest -= len(d); h.update(d)
            if behalten: puffer += d
            if time.time() - letzte > 5:
                letzte = time.time(); print("  ... %.0f %%" % (100.0 * pos / groesse), flush=True)
        if rest: note("  FEHLER: %s ist abgeschnitten, es fehlen %d Byte" % (typ, rest))
        liste.append((typ, laenge, datum, zeit))
        note("  %-18s %12d  %s %s  hw=%s  %s" % (typ, laenge, datum, zeit, hw.split(b"\0")[0].decode("ascii", "ignore"), h.hexdigest()[:16]))
        if klein and "RECOVERY" not in typ.upper() and ("VER" in typ.upper() or "TYPE" in typ.upper()):
            for x in texte(bytes(puffer))[:40]: note("        " + x)
        if behalten and puffer:
            with open(os.path.join(ZIEL, re.sub(r"[^\w.-]", "_", vorsatz + "_" + typ) + ".bin"), "wb") as f: f.write(puffer)
        lies(-pos % 4)
    note("  %d Partitionen, %.0f Sekunden" % (len(liste), time.time() - t0))
    return liste


def siebenzip():
    return next((p for p in SIEBENZIP if os.path.exists(p)), None) or shutil.which("7z")


def sz(prog, *arg):
    q = subprocess.run([prog, *arg], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return q.returncode, q.stdout.decode("utf-8", "replace")


def entpacke_archiv(pfad):
    """RAR mit 7-Zip in einen eigenen Ordner entpacken. Gibt den Ordner zurueck oder None."""
    prog = siebenzip()
    if not prog: note("STOPP: 7-Zip nicht gefunden."); return None
    for pw in PASSWOERTER:
        rc, aus = sz(prog, "l", "-slt", "-sccUTF-8", "-p" + pw, "--", pfad)
        if rc: continue
        eintraege = []
        for block in aus.replace("\r", "").split("----------\n", 1)[-1].split("\n\n"):   # Windows trennt mit CRLF
            d = dict(z.split(" = ", 1) for z in block.split("\n") if " = " in z)
            if d.get("Path") and d.get("Folder", "-") != "+" and not d.get("Attributes", "").startswith("D") and d.get("Size", "").isdigit():
                eintraege.append((int(d["Size"]), d["Path"], d.get("Encrypted") == "+"))
        dateien = [e for e in eintraege if e[0]]
        if not dateien: continue
        probe = min([e for e in dateien if e[2]] or dateien)[1]   # nur eine verschluesselte Datei beweist das Passwort
        print("Passwort wird getestet...", flush=True)
        rc, _ = sz(prog, "t", "-p" + pw, "--", pfad, probe)
        if rc: continue
        note("\n== Inhalt des Archivs ==")
        for g, n, v in eintraege: note("  %12d  %s%s" % (g, n, "  [verschluesselt]" if v else ""))
        if any(v for _, _, v in eintraege): note("Passwort gefunden: " + pw)
        ordner = os.path.join(ZIEL, "paket")
        ziele = [(g, os.path.join(ordner, *re.split(r"[\\/]", n))) for g, n, _ in eintraege]
        if all(os.path.isfile(z) and os.path.getsize(z) == g for g, z in ziele):
            note("Schon entpackt, Dateigroessen stimmen."); return ordner
        summe = sum(e[0] for e in eintraege); frei = shutil.disk_usage(ZIEL).free
        if frei < summe + 2e9: note("STOPP: zu wenig Platz, noetig sind etwa %s, frei sind %s." % (gb(summe + 2e9), gb(frei))); return None
        shutil.rmtree(ordner, ignore_errors=True); os.makedirs(ordner, exist_ok=True)
        print("Wird entpackt, das dauert ein paar Minuten...", flush=True)
        rc, aus = sz(prog, "x", "-y", "-p" + pw, "-o" + ordner, "--", pfad)
        if rc: note("FEHLER beim Entpacken (7-Zip %d): %s" % (rc, aus.strip()[-400:])); return None
        note("Entpackt ohne Pruefsummenfehler."); return ordner
    note("STOPP: Das Archiv laesst sich nicht oeffnen. Entweder ist das Passwort ein anderes oder der Download ist defekt."); return None


def pruefe_zip(quelle, name, alle):
    """Ein Huawei-Teilpaket (update_sd*.zip) auswerten."""
    vor = os.path.splitext(os.path.basename(name))[0]
    with zipfile.ZipFile(quelle) as y:
        liste = y.infolist()
        for j in liste: note("  %12d  %s%s" % (j.file_size, j.filename, "  [verschluesselt]" if j.flag_bits & 1 else ""))
        if any(j.flag_bits & 1 for j in liste): raise ValueError("ZIP ist passwortgeschuetzt")
        for j in liste:
            u = j.filename.upper()
            if u.endswith((".APP", "UPDATE-BINARY", "/")) or j.file_size > 4 << 20: continue
            d = y.read(j)
            with open(os.path.join(ZIEL, re.sub(r"[^\w.-]", "_", vor + "_" + j.filename)), "wb") as f: f.write(d)
            if "VER" in u and j.file_size <= KLEIN:
                note("  -- %s" % j.filename)
                for x in texte(d)[:60]: note("        " + x)
        for j in liste:
            if j.filename.upper().endswith(".APP"):
                note("  -- %s" % j.filename)
                with y.open(j) as s: alle.append((name, lies_app(s, j.file_size, vor)))


def pruefe_aussen(pfad, alle):
    """Aeusseres ZIP: innere ZIPs direkt lesen, wenn sie unkomprimiert drinliegen, sonst entpacken."""
    fehler = 0
    with zipfile.ZipFile(pfad) as z:
        liste = z.infolist()
        note("\n== Inhalt von %s ==" % os.path.basename(pfad))
        for i in liste: note("  %12d  %s%s" % (i.file_size, i.filename, "  [verschluesselt]" if i.flag_bits & 1 else ""))
        if any(i.flag_bits & 1 for i in liste): note("STOPP: ZIP ist passwortgeschuetzt."); return 1
        for i in liste:
            if not i.filename.lower().endswith(".zip"): continue
            note("\n== %s ==" % i.filename)
            try:
                if i.compress_type == zipfile.ZIP_STORED:
                    quelle = io.BufferedReader(Fenster(pfad, datenstart(pfad, i), i.file_size), 1 << 20)
                else:
                    frei = shutil.disk_usage(ZIEL).free
                    if frei < i.file_size + 2e9: note("STOPP: zu wenig Platz, frei sind %s." % gb(frei)); return fehler + 1
                    print("  wird entpackt...", flush=True)
                    ab = os.path.join(ZIEL, os.path.basename(i.filename))
                    with z.open(i) as s, open(ab, "wb") as o: shutil.copyfileobj(s, o, 1 << 22)
                    quelle = open(ab, "rb")
                with quelle: pruefe_zip(quelle, i.filename, alle)
            except (zipfile.BadZipFile, ValueError, OSError, EOFError) as e:
                note("FEHLER in %s: %s" % (i.filename, e)); fehler += 1
    return fehler


def main():
    open(LOG, "w", encoding="utf-8").close()
    pfad = finde()
    if not pfad: note("STOPP: keine passende Datei im Downloads-Ordner gefunden."); return 1
    note("Start %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    note("Datei: %s, %d Byte" % (os.path.basename(pfad), os.path.getsize(pfad)))
    os.makedirs(ZIEL, exist_ok=True)
    print("Pruefsumme wird berechnet, das dauert ein paar Minuten...", flush=True)
    m = hashlib.md5()
    with open(pfad, "rb") as f:
        for d in iter(lambda: f.read(1 << 22), b""): m.update(d)
    bekannt = MD5_BEKANNT.get(m.hexdigest())
    note("MD5 %s %s" % (m.hexdigest(), "stimmt mit der Downloadseite: " + bekannt if bekannt else "steht nicht in der Liste bekannter Pakete"))
    alle = []; fehler = 0
    with open(pfad, "rb") as f: kopf = f.read(4)
    if kopf[:2] == b"PK":    # is_zipfile() taugt hier nicht: ein RAR mit gespeichertem ZIP am Ende gilt sonst selbst als ZIP
        if not zipfile.is_zipfile(pfad): note("STOPP: ZIP unvollstaendig, Download defekt."); return 1
        fehler = pruefe_aussen(pfad, alle)
    else:
        ordner = entpacke_archiv(pfad)
        if not ordner: return 1
        for wo, _, namen in os.walk(ordner):
            for n in sorted(namen):
                p = os.path.join(wo, n); kurz = os.path.relpath(p, ordner)
                try:
                    if n.lower().endswith(".zip"):
                        with zipfile.ZipFile(p) as t: direkt = any(x.upper().endswith(".APP") for x in t.namelist())
                        if direkt:
                            note("\n== %s ==" % kurz); pruefe_zip(p, kurz, alle)
                        else: fehler += pruefe_aussen(p, alle)
                    elif n.upper().endswith("UPDATE.APP"):
                        note("\n== %s ==" % kurz)
                        with open(p, "rb") as s: alle.append((kurz, lies_app(s, os.path.getsize(p), re.sub(r"\W", "_", os.path.dirname(kurz)) or "direkt")))
                    elif n.lower().endswith((".exe", ".bat", ".cmd", ".msi", ".ps1")):
                        note("HINWEIS: Programm im Paket, nicht starten: " + kurz)
                except (zipfile.BadZipFile, ValueError, OSError, EOFError) as e:
                    note("FEHLER in %s: %s" % (kurz, e)); fehler += 1
    note("\n== Zusammenfassung ==")
    note("Pakete mit Partitionen: %d, Fehler: %d" % (len(alle), fehler))
    for n, l in alle: note("  %s: %s" % (n, ", ".join(p[0] for p in l)))
    gut = bool(alle) and not fehler
    note("FERTIG" if gut else "NICHT IN ORDNUNG")
    return 0 if gut else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        note("ABBRUCH: %s: %s" % (type(e).__name__, e)); sys.exit(1)
