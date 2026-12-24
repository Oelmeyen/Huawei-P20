# Hilfe

Jedes Skript schreibt sein Protokoll in den Ordner `skripte`. Wer Protokolle öffentlich postet, sollte vorher Seriennummer und Benutzernamen entfernen.

| Skript | Protokoll |
| --- | --- |
| `00_einrichten.ps1`, `01_status.ps1` | `einrichten.txt`, `status.txt` |
| `02_probelauf.ps1` | `vorbereitung.txt`, `probelauf.txt` |
| `03_fortsetzen.ps1`, `04_entsperren.ps1`, `05_pruefen.ps1` | `fortsetzen.txt`, `entsperren.txt`, `pruefen.txt` |
| `06_firmware_pruefen.ps1` | `firmware.txt` |
| `07_sicherung.ps1` | `testpoint.txt`, `sicherung.txt` |
| `08_vorbereiten.ps1`, `09_flashen.ps1` | `flashen.txt`, `testpoint.txt` |
| `10_rom_vorbereiten.ps1`, `11_rom_flashen.ps1`, `12_diagnose.ps1` | `rom.txt`, `rom_flash.txt`, `diagnose.txt` |

## USB und Treiber

**Windows meldet „Unbekanntes USB-Gerät“.** Bei uns half ein neuer Steckversuch. `usb_test.ps1` zeigt drei Minuten lang live, was Windows am Anschluss erkennt. Damit lassen sich Kabel und Anschlüsse schnell durchprobieren.

**Im Geräte-Manager steht nur `USB SER`.** Der Testpoint hat funktioniert, es fehlt die Zuweisung des Treibers. HiSuite installieren, `00_einrichten.ps1` und `02_probelauf.ps1 -Vorbereiten` ausführen. Danach weisen die Skripte den Treiber selbst zu, ohne Testsignatur-Modus.

**Statt des Testpoints kommt der Ladebildschirm.** Akkustecker lösen, USB ab, noch einmal. Wahrscheinlich hatte die Pinzette keinen guten Kontakt zum Punkt oder zur Abschirmung.

## Unlock

**`invalid literal for int() with base 16: '...\x00'`** Das ist ein Fehler im ursprünglichen k970unlock 0.9.0. Unser EML-L29 beendet Antworten mit einem NUL-Byte. In der Fassung hier ist das behoben.

**Nach `04_entsperren.ps1` steht weiter `locked`.** Unter EMUI 12 ist das normal, siehe [Technik](TECHNIK.md#warum-emui-12-den-eintrag-ignoriert). Weiter mit Schritt 7.

## Sackgassen beim Downgrade

**HiSuite ohne Proxy** bietet ab EMUI 12.0.0.225 keine ältere Version an, weder in Version 14.0.0.380 noch in 10.0.1.100:

<img src="../bilder/hisuite14_keine_rueckstufung.png" width="420" alt="HiSuite 14 meldet neueste Version"> <img src="../bilder/hisuite10_keine_rueckstufung.png" width="420" alt="HiSuite 10 meldet dasselbe">

**HiSuite Proxy** scheiterte bei uns schon im September am Download. Achtung: Das Fenster zeigte noch Pakete für `BLA`, also für das Mate 10 Pro. So nicht auf SETUP klicken.

<img src="../bilder/hisuite_proxy_falsches_modell.png" width="360" alt="HiSuite Proxy mit Paketen für BLA">

**Tote Links.** Mehrere Firmware-Einträge bei AndroidFileHost haben keinen Server mehr. Der Link in der Anleitung funktionierte am 24.12.2026.

<img src="../bilder/androidfilehost_tot.png" width="480" alt="AndroidFileHost: no mirrors found">

## EMUI 9.1 schreiben

**`status.txt bestaetigt kein EML-L29`** Schritt 2 der Anleitung fehlt, oder es ist ein anderes Modell. Diese Sperre nicht umgehen.

**`STOPP` oder `ANGEHALTEN` mitten im Schreiben.** Nichts abziehen, nichts neu starten. `09_flashen.ps1` noch einmal starten, es erkennt den laufenden Loader und setzt an derselben Stelle fort. Der `xloader`, also der erste Teil der Startkette, wird absichtlich zuletzt geschrieben.

**Der Loader läuft nicht mehr.** Testpoint noch einmal auslösen und `09_flashen.ps1` starten. Der Testpoint-Modus steckt im Chip selbst und hängt nicht vom Inhalt des Speichers ab.

## LeaOS startet nicht

So sah unser erster Versuch aus, über zehn Minuten lang:

<img src="../bilder/erster_start_haengt.jpg" width="260" alt="P20 bleibt auf der Warnung stehen">

Kein USB-Gerät am PC, kein ADB. Sehr wahrscheinlich lag es an zwei Merkern im leeren Datenabbild, Details stehen in der [Technik](TECHNIK.md#das-leere-datenabbild). Das Abbild in diesem Projekt ist die korrigierte Fassung. Falls du trotzdem hängst:

1. Ein/Aus-Taste lange halten, bis das Telefon ausgeht.
2. Leiser-Taste halten und USB einstecken, bis der Fastboot-Bildschirm kommt.
3. Datenbereich und Cache neu schreiben:

```powershell
powershell -ExecutionPolicy Bypass -File .\11_rom_flashen.ps1 -NurDaten
```

`12_diagnose.ps1` prüft vorher, ob sich das Telefon überhaupt noch am PC meldet.

**`/data` nicht mit dem Huawei-Recovery formatieren.** Laut der Anleitung für das Honor Play endet das in einer Startschleife.

**OrangeFox für `emily`** (R11.3, Februar 2026) ist für die Speicheraufteilung von EMUI 10 und 12 gebaut. Unter EMUI 9.1 findet es System, Vendor und Product nicht. Für diesen Weg wird es nicht gebraucht.

## Rückweg

Beide Rückwege sind in der Simulation durchgespielt, am Gerät aber nie gebraucht worden.

**Von LeaOS zu EMUI 9.1**, im normalen Fastboot-Modus, Startwort `EMUI`:

```powershell
powershell -ExecutionPolicy Bypass -File .\11_rom_flashen.ps1 -Zurueck
```

**Von EMUI 9.1 oder LeaOS zu EMUI 12**, über den Testpoint aus der eigenen Sicherung, Startwort `ZURUECK`:

```powershell
powershell -ExecutionPolicy Bypass -File .\09_flashen.ps1 -Zurueck
```

Danach meldet sich der Bootloader wieder als gesperrt, weil EMUI 12 den Eintrag nicht beachtet. Die Sicherung gehört nur zu dem Telefon, von dem sie stammt. Auf ein anderes darf sie nie.
