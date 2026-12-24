# Anleitung

Alle Befehle laufen in PowerShell im Ordner `skripte`. Jeder Schritt nennt die Ausgabe, an der du den Erfolg erkennst. Kommt sie nicht, nicht weitermachen und in der [Hilfe](HILFE.md) nachsehen.

Der Testpoint wird dreimal gebraucht: für den Unlock (Schritt 5), für die Sicherung (Schritt 8) und für EMUI 9.1 (Schritt 10).

## Was du brauchst

**Hardware**

- Huawei P20 EML-L29 mit EMUI 12.0.0.225 (C432), Akku gut geladen
- Windows-PC mit 64 Bit und etwa 40 GB freiem Speicher
- USB-Kabel, das Daten überträgt, am besten direkt an einem Anschluss des PCs
- Werkzeug zum Öffnen der verklebten Rückseite und eine feine Metallpinzette

**Programme**

- [Python 3.11, 64 Bit](https://www.python.org/downloads/)
- [7-Zip](https://www.7-zip.org/)
- [HiSuite 14 von Huawei](https://consumer.huawei.com/en/support/hisuite/). Gebraucht wird nur der Treiber darin.

**Dateien**, beide in den Downloads-Ordner

| Datei | Quelle | Größe und Prüfsumme |
| --- | --- | --- |
| `EML-L29 9.1.0.380(C43210R1P12T8).rar` | [AndroidFileHost](https://androidfilehost.com/?fid=10620683726822057432) | 4.565.452.986 Byte, MD5 `7933b3b4ef887d8901d7465c3c85e0c3` |
| `LeaOS-21.0-20260118-iceows-google-pot.img.xz` | [SourceForge, Ordner LeaOS-21.0](https://sourceforge.net/projects/altairfr-huawei/files/LeaOS-21.0/) | 1.357.554.880 Byte, SHA-256 `94521d0c3f52151811d912153c1b1b14634edc17af86e02c53f52baf8a9d0de5` |

Bei SourceForge nicht den großen grünen Knopf nehmen, der lieferte bei uns ein ROM für ein anderes Modell. Klick die Datei mit genau diesem Namen an. Ihre SHA-256 haben wir selbst berechnet, eine Vergleichssumme des Entwicklers haben wir nicht gefunden.

## Schritt 1: PC einrichten

PowerShell **als Administrator** öffnen und in den Ordner `skripte` wechseln. Der Pfad hängt davon ab, wie du entpackt hast. Mit „Alle extrahieren“ von Windows liegt der Projektordner meist noch einmal in einem gleichnamigen Ordner.

```powershell
cd "$env:USERPROFILE\Downloads\Huawei-P20-main\skripte"
powershell -ExecutionPolicy Bypass -File .\00_einrichten.ps1
```

Das Skript holt libusb, die Werks-Loader und Googles platform-tools und prüft Python, Treiber und Speicherplatz.

Erwartet: `EINRICHTUNG FERTIG`

## Schritt 2: Telefon vorbereiten und auslesen

Das Telefon ist noch zu und läuft normal.

1. In den Einstellungen siebenmal auf die Buildnummer tippen, das schaltet die Entwickleroptionen frei.
2. Dort „USB-Debugging“, „ADB-Debugging im Modus Nur laden zulassen“ und „OEM-Entsperrung“ einschalten.
3. HiSuite auf dem PC ganz beenden, Telefon per USB anschließen und die Abfrage am Telefon bestätigen.

```powershell
powershell -ExecutionPolicy Bypass -File .\01_status.ps1
```

Erwartet:

```text
ro.product.model = EML-L29
ro.huawei.build.display.id = EML-L29 12.0.0.225(C432E5R1P1)
```

Dieser Schritt ist Pflicht. `09_flashen.ps1` verweigert später den Start, wenn hier kein EML-L29 erkannt wurde. Der Werks-Loader selbst kennt nämlich nur den Chip, nicht das Modell.

## Schritt 3: Treiber und Fastboot testen

```powershell
powershell -ExecutionPolicy Bypass -File .\02_probelauf.ps1 -Vorbereiten
```

Das Telefon startet kurz in den Fastboot-Modus und wieder zurück.

Erwartet: `VORBEREITUNG FERTIG`, davor zweimal `LOCKED`

## Schritt 4: Telefon öffnen und Testpoint finden

Telefon ausschalten, USB abziehen, Rückseite öffnen und die Abdeckung über der Platine entfernen. Das Öffnen selbst haben wir nicht dokumentiert, such dir dafür eine bebilderte Anleitung für das P20.

![Lage des Testpoints](../bilder/testpoint_lage.svg)

Der Testpoint ist der **oberste** runde Goldpunkt rechts neben dem goldenen Schraubring und links neben dem kleinen Steckverbinder, direkt unter der silbernen Abschirmung. Die Zeichnung ist nur eine Orientierung, maßgeblich ist das Foto. Der rote Pfeil zeigt auf den richtigen Punkt:

<a href="https://support.passware.com/hc/article_attachments/360098924234"><img src="https://support.passware.com/hc/article_attachments/360098924234" width="560" alt="Geöffnetes Huawei P20, ein roter Pfeil markiert den Testpoint unter der silbernen Abschirmung"></a>

*Foto: [Passware](https://support.passware.com/hc/article_attachments/360098924234), von dort eingebunden. Ein Klick öffnet es in voller Größe, zum Hineinzoomen.*

### So löst du den Testpoint aus

Das gilt für alle drei Durchgänge:

1. Telefon ist aus, USB ist ab, Akkustecker ist gelöst. Mit angestecktem Akku landete unser erster Versuch im Ladebildschirm. Ob der Akku beim ersten geglückten Durchgang ab war, haben wir nicht notiert.
2. Das jeweilige Skript starten und warten, bis es `Warte auf Testpoint-Modus` meldet.
3. Mit der Pinzette den Testpoint und die silberne Abschirmung gleichzeitig berühren und halten.
4. USB einstecken, drei Sekunden warten, Pinzette weg.

Drei hohe Töne heißen: erkannt, nichts mehr anfassen. Ein tiefer Ton heißt: normal gestartet, USB abziehen und noch einmal. Das Skript wartet 60 Minuten, du kannst also in Ruhe üben.

Mit gelöstem Akku kommt der Strom nur noch über USB. Kabel und Telefon ruhig liegen lassen, bis das Skript fertig ist.

## Schritt 5: Unlock-Eintrag schreiben

Zuerst der Probelauf. Er lädt den Werks-Loader in den Arbeitsspeicher, sichert NVME und OEMINFO und schreibt nichts:

```powershell
powershell -ExecutionPolicy Bypass -File .\02_probelauf.ps1
```

Erwartet:

```text
matches - safe to proceed
Dry run finished. Nothing was written.
```

Der Loader läuft jetzt noch im Telefon. Kabel dranlassen und direkt weiter. Falls der Probelauf nach dem Hochladen abgebrochen ist, setzt `03_fortsetzen.ps1` ihn ohne neuen Testpoint fort.

```powershell
powershell -ExecutionPolicy Bypass -File .\04_entsperren.ps1
```

Zum Bestätigen `UNLOCK` in Großbuchstaben eintippen.

Erwartet:

```text
the device wrote its own unlock record - that is the whole trick
unlock record written.
```

## Schritt 6: Status prüfen

```powershell
powershell -ExecutionPolicy Bypass -File .\05_pruefen.ps1
```

Das Skript startet das Telefon neu und sagt, wann du Akku und USB wieder anstecken sollst.

Erwartet: Der Loader im RAM meldet `UNLOCKED`, der Original-Bootloader **weiter `LOCKED`**. Das ist kein Fehler. EMUI 12 beachtet den Eintrag nicht, er bleibt aber gespeichert.

## Schritt 7: EMUI 9.1 prüfen

```powershell
powershell -ExecutionPolicy Bypass -File .\06_firmware_pruefen.ps1
```

Das Skript findet das RAR im Downloads-Ordner, vergleicht die MD5, entpackt es und listet alle Partitionen. Das Passwort nennt der [Anbieter auf seiner Seite](https://ministryofsolutions.com/huawei-eml-l29-emui-9-1-firmware-380/), das Skript kennt es.

Erwartet: `Pakete mit Partitionen: 2, Fehler: 0` und `FERTIG`

## Schritt 8: Alles sichern

Zweiter Testpoint-Durchgang. Es wird nur gelesen, rund 16 GB in etwa zehn Minuten.

```powershell
powershell -ExecutionPolicy Bypass -File .\07_sicherung.ps1
```

Erwartet: `Gesichert: 82, Fehler: 0` und `SICHERUNG FERTIG`

Ohne diese Sicherung gibt es keinen Weg zurück auf EMUI 12. Persönliche Daten sind **nicht** dabei, `userdata` wird ausgelassen.

## Schritt 9: EMUI 9.1 vorbereiten

Ohne Telefon. Holt 42 Partitionen aus dem Paket und rechnet Signaturen, Größen und Zieladressen nach.

```powershell
powershell -ExecutionPolicy Bypass -File .\08_vorbereiten.ps1
```

Erwartet: `18 signierte Teile nachgerechnet und in Ordnung, 0 nicht` und `VORBEREITUNG FERTIG`

## Schritt 10: EMUI 9.1 schreiben

> [!CAUTION]
> Ab hier wird es ernst. Danach sind alle Daten auf dem Telefon weg. Kein Energiesparmodus, kein Windows-Update, Kabel nicht berühren.

Dritter Testpoint-Durchgang:

```powershell
powershell -ExecutionPolicy Bypass -File .\09_flashen.ps1
```

Das Skript ergänzt zuerst die Sicherung, prüft die Aufteilung des Speichers und fragt dann nach. Erst nach `FLASHEN` in Großbuchstaben wird geschrieben. Jeder Teil wird sofort zurückgelesen und verglichen. Bei uns dauerte das zehn Minuten.

Erwartet:

```text
Signaturkoepfe vollstaendig: 18
FLASHEN FERTIG
ENDE (0)
```

Bricht es ab, Telefon und Kabel so lassen und dasselbe Skript noch einmal starten. Es macht an derselben Stelle weiter.

Danach den Ordner `skripte\backups` auf ein zweites Laufwerk kopieren. Erst jetzt ist er vollständig.

## Schritt 11: Offenen Bootloader bestätigen

USB ab, Akku an, normal einschalten. Jetzt erscheint die Warnung, dann startet EMUI 9.1:

<img src="../bilder/entsperrt_warnung.jpg" width="260" alt="Warnung beim Start: Your device has been unlocked and can't be trusted">

EMUI nicht einrichten und keine Updates zulassen. Telefon ausschalten, dann:

```powershell
powershell -ExecutionPolicy Bypass -File .\05_pruefen.ps1
```

Leiser-Taste halten und dabei USB einstecken.

Erwartet:

```text
(bootloader)  unlocked
(bootloader)  FB LockState: LOCKED
(bootloader)  USER LockState: UNLOCKED
```

`FB LockState: LOCKED` ist normal, entscheidend sind die beiden anderen Zeilen. Die Rückseite kannst du ab jetzt schließen, der Testpoint wird nicht mehr gebraucht.

## Schritt 12: LeaOS prüfen und entpacken

```powershell
powershell -ExecutionPolicy Bypass -File .\10_rom_vorbereiten.ps1
```

Erwartet: `ROM BEREIT`

## Schritt 13: LeaOS schreiben

Telefon aus, Leiser-Taste halten, USB einstecken, bis der Fastboot-Bildschirm kommt.

```powershell
powershell -ExecutionPolicy Bypass -File .\11_rom_flashen.ps1
```

Das Skript prüft Modell und Bootloader und schreibt nach der Eingabe `LEAOS` ein leeres Datenabbild, den Cache und das System.

![PowerShell beim Schreiben von LeaOS](../bilder/leaos_flash_powershell.png)

Die Meldung `Invalid sparse file format at header magic` ist harmlos. Fastboot stellt damit nur fest, dass das Abbild nicht im Sparse-Format vorliegt, und zerlegt es selbst.

## Schritt 14: Erster Start

USB dranlassen, das Skript beobachtet den Start. Bei uns meldete sich das Telefon nach knapp zwei Minuten am PC, kurz darauf stand die Einrichtung von LeaOS auf dem Bildschirm.

Bleibt die Warnung länger als zehn Minuten stehen, hilft der Abschnitt [LeaOS startet nicht](HILFE.md#leaos-startet-nicht).

Danach WLAN, SIM, Ton, Kameras, Bluetooth, GPS und Fingerabdruck testen. Auf dem Honor Play mit demselben Chip brauchte die Kamera einen Zusatzfix, und nach dem Einlegen einer SIM war ein Neustart nötig. Banking-Apps und Google Wallet können wegen des offenen Bootloaders ablehnen.
