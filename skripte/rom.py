# Wartet auf den ROM-Download, prueft und entpackt ihn. Spricht nicht mit dem Telefon.
import hashlib, lzma, os, sys, time
HIER = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HIER, "rom.txt"); ZIEL = os.path.join(HIER, "rom")
NAME, GEPACKT, ENTPACKT = "LeaOS-21.0-20260118-iceows-google-pot.img.xz", 1357554880, 2197798912     # Groessen laut Honor-Play-Anleitung
SYSTEM = 2608857088                                                                                  # system_a laut Partitionstabelle 9.1.0.380
LEER = "2e37c8922310fc3a09f380f8b236b22fa92e020bbaa0f86380058b1b15ff7e92"


def note(t):
    print(t, flush=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(t + "\n")


def suchorte():
    """Projektordner und Downloads-Ordner des Benutzers."""
    return [o for o in dict.fromkeys(os.path.abspath(x) for x in (os.path.dirname(HIER), os.path.join(os.path.expanduser("~"), "Downloads"))) if os.path.isdir(o)]


def suche():
    for wurzel in suchorte():
        for wo, ordner, namen in os.walk(wurzel):
            ordner[:] = [o for o in ordner if os.path.join(wo, o) != HIER]      # die eigenen Arbeitsordner nicht durchsuchen
            if NAME in namen: return os.path.join(wo, NAME)


def main():
    open(LOG, "w", encoding="utf-8").close(); note("Start " + time.strftime("%Y-%m-%d %H:%M:%S")); os.makedirs(ZIEL, exist_ok=True)
    ende = time.time() + 7200; p = None; gemeldet = False
    while time.time() < ende:
        p = suche()
        if p and os.path.getsize(p) >= GEPACKT: break
        if not gemeldet: print("Warte auf den Download von %s im Downloads-Ordner oder im Projektordner. Fenster offen lassen." % NAME, flush=True); gemeldet = True
        time.sleep(5)
    else: note("STOPP: Download nicht gefunden oder unvollstaendig."); return 1
    note("Datei: %s, %d Byte" % (p, os.path.getsize(p)))
    if os.path.getsize(p) != GEPACKT: note("STOPP: Groesse weicht ab, erwartet %d Byte." % GEPACKT); return 1
    h, hp = hashlib.sha256(), hashlib.sha256(); neu = os.path.join(ZIEL, "system.neu"); n = 0; kopf = b""; letzte = time.time()
    with open(p, "rb") as f:
        for d in iter(lambda: f.read(1 << 22), b""): hp.update(d)
    note("SHA-256 gepackt:  " + hp.hexdigest()); print("Wird entpackt, das dauert ein paar Minuten...", flush=True)
    try:
        with lzma.open(p) as f, open(neu, "wb") as o:                    # xz prueft dabei seine eigenen Pruefsummen
            for d in iter(lambda: f.read(1 << 22), b""):
                if not kopf: kopf = d[:4096]
                o.write(d); h.update(d); n += len(d)
                if time.time() - letzte > 5: letzte = time.time(); print("  ... %.0f %%" % (100 * n / ENTPACKT), flush=True)
    except (lzma.LZMAError, EOFError) as e: note("STOPP: Datei ist beschaedigt: %s" % e); return 1
    art = "erofs" if kopf[1024:1028] == b"\xe2\xe1\xf5\xe0" else "ext4" if kopf[1080:1082] == b"\x53\xef" else "sparse" if kopf[:4] == b"\x3a\xff\x26\xed" else "unbekannt"
    note("Entpackt: %d Byte, Dateisystem %s" % (n, art)); note("SHA-256 entpackt: " + h.hexdigest())
    if n != ENTPACKT or n > SYSTEM or art not in ("erofs", "ext4"): note("STOPP: Inhalt ist nicht wie erwartet."); return 1
    os.replace(neu, os.path.join(ZIEL, "system.img"))
    with open(os.path.join(ZIEL, "userdata_leer.img"), "rb") as f: ok = hashlib.sha256(f.read()).hexdigest() == LEER
    note("Leere Datenpartition: " + ("in Ordnung" if ok else "FEHLT ODER FALSCH"))
    note("ROM BEREIT" if ok else "STOPP"); return 0 if ok else 1


if __name__ == "__main__":
    try: sys.exit(main())
    except Exception as e: note("ABBRUCH: %s: %s" % (type(e).__name__, e)); sys.exit(1)
