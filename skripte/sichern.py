# Liest Partitionen aus dem Telefon in Dateien. Schreibt NICHTS ins Telefon.
# Nutzt den Werks-Loader im RAM, den k970unlock.py hochlaedt. Einzelne Fehler brechen den Lauf nicht ab.
import datetime, hashlib, os, re, shutil, struct, sys, time
import k970unlock as k

HIER = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HIER, "sicherung.txt")
STUECK = 0x200000                        # groesster Block, der sich auf diesem Telefon bewaehrt hat
RAM_START, RAM_LEN, RAM_STUECK = 0x16800000, 0x5B7000, 0x100000       # der Loader selbst, zur Auswertung
MIT_A = """xloader fastboot vector trustfirmware teeos vbmeta dts dto kernel hhee hisee_img hisee_fs isp_boot isp_firmware fw_hifi fw_lpm3
 sensorhub recovery_ramdisk recovery_vendor recovery_vbmeta erecovery_kernel erecovery_ramdisk erecovery_vendor erecovery_vbmeta modem_fw
 modemnvm_update modemnvm_cust eng_system eng_vendor version preload patch cust odm vendor product system boot ramdisk vendor_boot vrl uce bl2""".split()
OHNE_A = """ptable gpt frp persist reserved1 reserved2 reserved3 reserved4 reserved5 reserved6 reserved7 reserved8 reserved9 reserved10 secure_storage
 modemnvm_factory modemnvm_backup modemnvm_img modemnvm_system splash splash2 bootfail_info misc dfx rrecord hibench_data hisitest0 hisitest1 hisitest2
 metadata super preas preavs preload_new hibernate kpatch cache dbackup vrl_backup trusted_firmware modem_secure modem_om dqe ddr_para lowpower_para
 batt_tp_para bl31 log bootloader veritykey hyperhold""".split()
KERN = ("fastboot", "oeminfo", "nvme", "kernel", "vbmeta", "trustfirmware")   # ohne diese gilt die Sicherung als unvollstaendig


def note(t=""):
    print(t, flush=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(str(t) + "\n")


class LoaderWeg(Exception): pass


def abgleichen(fb):
    """Nach einem Fehler: Restdaten verwerfen und pruefen, ob der Loader noch antwortet."""
    for _ in range(4):
        leer = 0
        while leer < 2:
            try: fb.ep_in.read(0x100000, timeout=700); leer = 0
            except Exception: leer += 1
        try:
            if k.EXPECT_PRODUCT in fb.send("getvar:product", timeout=4000): return
        except Exception: pass
        time.sleep(1)
    raise LoaderWeg("Loader antwortet nicht mehr")


def ort(fb, name):
    """(Start, Laenge) laut Loader oder None."""
    try: a = fb.send("getvar:storage:" + name, timeout=5000)
    except Exception: abgleichen(fb); return None
    m = re.fullmatch(r"(?:0x)?([0-9a-fA-F]+):(?:0x)?([0-9a-fA-F]+)(?::.*)?", a.strip())
    if not m: return None
    s, n = int(m[1], 16), int(m[2], 16)
    return (s, n) if n else None


def kopfname(d):
    """Huaweis signierte Abbilder nennen ihren Namen ab Byte 0x1c."""
    r = d[0x1c:0x3c].split(b"\0")[0]
    if d[:8] == b"\0" * 8 and re.fullmatch(rb"[a-z0-9_]{3,31}", r): return r.decode()
    for z, t in ((b"ANDROID!", "bootimg"), (b"AVB0", "avb"), (b"OEM_INFO", "oeminfo"), (b"EFI PART", "gpt")):
        if d[:4096].find(z) in (0, 512): return t
    if d[1024:1028] == b"\xe2\xe1\xf5\xe0": return "erofs"
    if d[1080:1082] == b"\x53\xef": return "ext4"
    if d[1024:1028] == b"\x10\x20\xf5\xf2": return "f2fs"
    return "leer" if not d.strip(b"\0") else "leer (ff)" if not d.strip(b"\xff") else "?"


def dump(fb, ziel, name, nr):
    dst = os.path.join(ziel, name + ".img"); t = time.time(); o = ort(fb, name)     # waehlt den Speicherbereich im Loader aus
    if not o: raise RuntimeError("kein Ort")
    s, l = o; h = hashlib.sha256(); kopf = b""
    try:
        with open(dst, "wb") as f:
            p = 0
            while p < l:
                n = min(STUECK, l - p)
                d = fb._bulk_read("upload_storage:%x:%x" % (s + p, n), n, 15000)
                if not p: kopf = d[:4096]
                f.write(d); h.update(d); p += n
    except BaseException:
        os.remove(dst); raise
    note("  %-8s %-22s ab %#12x %12d  %s  %-16s %.0f s" % (nr, name, s, l, h.hexdigest()[:16], kopfname(kopf), time.time() - t))
    return l


def dumps(fb, ziel, namen, fertig, fehl):
    pech = 0
    for i, n in enumerate(namen, 1):
        nr = "%d/%d" % (i, len(namen))
        try: fertig[n] = dump(fb, ziel, n, nr); pech = 0
        except LoaderWeg: raise
        except Exception as e:
            fehl.append(n); note("  %-8s %-22s FEHLER: %s: %s" % (nr, n, type(e).__name__, e)); pech += 1
            abgleichen(fb)
            if pech >= 6: note("  sechs Fehler hintereinander, Rest dieser Gruppe wird uebersprungen"); return


def lade_loader():
    bdir = os.path.join(HIER, "bootloaders", "hisi970")
    if not k.wait_fastboot(1):
        bilder = k.verify_loader(bdir)
        port = k.find_idt_port() or k.wait_idt_port(180)
        k.upload_chain(port, bdir, bilder)
        if not k.wait_fastboot(180): raise RuntimeError("Loader meldet sich nicht")
    fb = k.FB(); prod = fb.send("getvar:product"); note("product = %r" % prod)
    if k.EXPECT_PRODUCT not in prod: raise RuntimeError("Das ist nicht der Werks-Loader")
    return fb


def loader_ram(fb, ziel):
    d = bytearray()
    try:
        while len(d) < RAM_LEN:
            n = min(RAM_STUECK, RAM_LEN - len(d)); d += fb._bulk_read("upload_memory:%x:%x" % (RAM_START + len(d), n), n, 15000)
    except Exception as e:
        note("Loader-Speicher nur bis %#x lesbar: %s" % (len(d), type(e).__name__)); abgleichen(fb)
    if d:
        with open(os.path.join(ziel, "_loader_ram.bin"), "wb") as f: f.write(d)
        note("Loader-Speicher gelesen: %d Byte" % len(d))


def rohtabellen(fb, ziel, orte):
    """Versucht, die echte Partitionstabelle zu lesen. Darf fehlschlagen."""
    for sel in [n for n in ("nvme", "kernel_a", "kernel", "xloader_a", "xloader") if n in orte]:
        for adr, n in ((0x1000, 0x5000), (0x0, 0x1000), (0x0, 0x200000)):
            try:
                if not ort(fb, sel): continue
                d = fb._bulk_read("upload_storage:%x:%x" % (adr, n), n, 5000)
                with open(os.path.join(ziel, "_roh_%s_%x.bin" % (sel, adr)), "wb") as f: f.write(d)
                note("  roh ueber %s ab %#x: %d Byte, Tabelle: %s" % (sel, adr, n, "ja" if b"EFI PART" in d else "nein"))
                if b"EFI PART" in d: break
            except LoaderWeg: raise
            except Exception as e:
                note("  roh ueber %s ab %#x: %s" % (sel, adr, type(e).__name__)); abgleichen(fb)


def main():
    open(LOG, "w", encoding="utf-8").close()
    note("Start %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    ziel = os.path.join(HIER, "backups", "voll_" + time.strftime("%Y%m%d_%H%M%S")); os.makedirs(ziel)
    fb = lade_loader(); fertig, fehl, orte = {}, [], {}
    try:
        note("== Bewaehrte Bereiche =="); dumps(fb, ziel, ["nvme", "oeminfo"], fertig, fehl)
        loader_ram(fb, ziel)
        note("== Partitionen laut Loader ==")
        try: a = fb.send("getvar:ptable", timeout=8000)
        except Exception as e: a = ""; note("  ptable: " + type(e).__name__); abgleichen(fb)
        note("  Antwort auf ptable: " + (re.sub(r"[^\x20-\x7e]+", " ", a)[:6000] or "leer"))
        eigene = re.findall(r"[a-z][a-z0-9_]{1,35}", a.lower())
        for n in dict.fromkeys([x + e for x in MIT_A for e in ("_a", "", "_b")] + OHNE_A + ["nvme", "oeminfo", "userdata"] + eigene):
            o = ort(fb, n)
            if o: orte[n] = o
        note("  " + " ".join("%s@%x+%x" % (n, *o) for n, o in orte.items()))
        gesehen, plan = {}, []
        for n, o in orte.items():                                        # kernel und kernel_a koennen dieselbe Stelle sein
            if n in fertig or n == "userdata": continue
            if o in gesehen: note("  %s liegt wie %s" % (n, gesehen[o])); continue
            gesehen[o] = n; plan.append(n)
        klein = sorted((n for n in plan if orte[n][1] <= 64 << 20), key=lambda n: (not n.startswith(("xloader", "fastboot", "trustfirmware", "vbmeta", "kernel", "ptable")), orte[n][1]))
        gross = sorted((n for n in plan if orte[n][1] > 64 << 20), key=lambda n: orte[n][1])
        summe = sum(orte[n][1] for n in klein + gross); frei = shutil.disk_usage(ziel).free
        note("== Kleine Partitionen: %d, danach grosse: %d, zusammen %.2f GB, frei %.1f GB ==" % (len(klein), len(gross), summe / 1e9, frei / 1e9))
        dumps(fb, ziel, klein, fertig, fehl)
        note("== Versuch: echte Partitionstabelle =="); rohtabellen(fb, ziel, orte)
        if frei < summe + 2e9: note("Zu wenig Platz, grosse Partitionen ausgelassen: " + " ".join(gross)); fehl += gross
        else: dumps(fb, ziel, gross, fertig, fehl)
    except LoaderWeg as e:
        note("Abgebrochen: %s. Alles oben Gelistete ist trotzdem gesichert." % e)
    fehlt = [x for x in KERN if not any(n == x or n.startswith(x + "_") for n in fertig)]
    note("Gesichert: %d, Fehler: %d %s" % (len(fertig), len(fehl), " ".join(fehl)))
    if fehlt: note("Es fehlen wichtige Teile: " + " ".join(fehlt))
    note("xloader dabei: " + ("ja" if any(n.startswith("xloader") for n in fertig) else "NEIN"))
    note("Ordner: " + ziel)
    gut = not fehlt and not fehl
    note("SICHERUNG FERTIG" if gut else "SICHERUNG UNVOLLSTAENDIG")
    return 0 if gut else 1


if __name__ == "__main__":
    try: sys.exit(main())
    except SystemExit: raise
    except BaseException as e:
        note("ABBRUCH: %s: %s" % (type(e).__name__, e)); sys.exit(1)
