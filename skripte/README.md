# Skripte

Die Nummern folgen der [Anleitung](../docs/ANLEITUNG.md). Bitte nicht ohne sie starten. Die Python-Dateien werden von den Skripten aufgerufen und müssen nicht einzeln gestartet werden.

| Skript | Aufgabe | Telefon | Schreibt ins Telefon |
| --- | --- | --- | --- |
| `00_einrichten.ps1` | Hilfsdateien holen und prüfen | nicht nötig | nein |
| `01_status.ps1` | Modell und Version auslesen | läuft normal | nein |
| `02_probelauf.ps1 -Vorbereiten` | Treiber und Fastboot testen | läuft normal | nein |
| `02_probelauf.ps1` | Loader laden, NVME und OEMINFO sichern | Testpoint | nein |
| `03_fortsetzen.ps1` | Abgebrochenen Probelauf fortsetzen | Loader läuft noch | nein |
| `04_entsperren.ps1` | Unlock-Eintrag schreiben | Loader läuft noch | **ja**, ein Eintrag |
| `05_pruefen.ps1` | Sperrstatus nach echtem Neustart lesen | siehe Anzeige | nein |
| `06_firmware_pruefen.ps1` | EMUI 9.1 prüfen und entpacken | nicht nötig | nein |
| `07_sicherung.ps1` | Alle Partitionen außer `userdata` sichern | Testpoint | nein |
| `08_vorbereiten.ps1` | EMUI 9.1 zerlegen und nachrechnen | nicht nötig | nein |
| `09_flashen.ps1` | EMUI 9.1 schreiben, `-Zurueck` für EMUI 12 | Testpoint | **ja**, löscht alles |
| `10_rom_vorbereiten.ps1` | LeaOS prüfen und entpacken | nicht nötig | nein |
| `11_rom_flashen.ps1` | LeaOS schreiben, `-NurDaten`, `-Zurueck` für EMUI 9.1 | Fastboot | **ja**, löscht alles |
| `12_diagnose.ps1` | Nachsehen, warum ein Start hängt | wie es hängt | nein |
| `usb_test.ps1` | Kabel und Anschlüsse testen | beliebig | nein |

Vor jedem Schreiben fragt das Skript nach einem Startwort. Alles andere bricht ab.

Die Skripte 02, 07 und 09 brauchen eine PowerShell mit Administratorrechten. Sicherungen landen in `backups`, Protokolle als Textdateien in diesem Ordner. Beides ist per `.gitignore` vom Hochladen ausgeschlossen.
