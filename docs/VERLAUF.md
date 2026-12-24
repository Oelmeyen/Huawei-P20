# Verlauf

Auch die Sackgassen stehen hier. Sie sparen dem Nächsten Zeit.

## September 2026: die ersten Versuche

- Ausgangslage: EML-L29, C432, EMUI 12.0.0.225, Bootloader `locked`. Ziel war ein neueres, freieres Android.
- Fastboot wurde erst erkannt, nachdem in Windows der Treiber `Android Bootloader Interface` zugewiesen war.
- HiSuite Proxy sollte auf EMUI 10.0.0.182 zurückstufen. Der Download scheiterte, einige Pakete gehörten zum Mate 10 Pro (BLA).
- Drei einzeln geladene Pakete mischten die Versionen 9.0.0, 10.0.1 und mehrere Regionen. Verworfen, nicht geflasht.
- Kirin Tool über den Testpoint: Windows zeigte `USB SER`, die Abfrage meldete kurz `unlocked`. Nach einem echten Neustart stand wieder `locked` da. Gemeldet hatte sich nur der Loader im Arbeitsspeicher.

## 23. Dezember 2026: der Unlock-Eintrag

| Zeit | Ereignis |
| --- | --- |
| Nachmittag | k970unlock 0.9.0 gefunden, acht Tage alt, belegt nur auf einem P20 Pro mit EMUI 9.1 |
| 23:07 | P20 am PC erkannt, zuvor nur „Unbekanntes USB-Gerät“ |
| 23:23 | Treiber und Fastboot bereit, Status `LOCKED` |
| 23:40 | Testpoint nach einem Fehlversuch erkannt, Loader läuft im RAM. Sicherung bricht an einem NUL-Byte ab |
| 23:43 | Fehler behoben, Probelauf bestanden, NVME und OEMINFO gesichert |
| 23:46 | Unlock-Eintrag geschrieben |
| 23:49 | Original-Bootloader von EMUI 12 meldet weiter `LOCKED` |
| 23:55 | HiSuite 14 bietet keine Rückstufung an |

Damit war klar: Der Eintrag allein reicht nicht, es braucht EMUI 9.1.

## 24. Dezember 2026: EMUI 9.1 und LeaOS

| Zeit | Ereignis |
| --- | --- |
| 00:07 | HiSuite 10 bietet auch keine Rückstufung an |
| 00:12 | Erster Firmware-Link tot |
| 00:22 | EMUI 9.1.0.380 geladen, MD5 stimmt, Paket geprüft |
| 00:31 | Erster Sicherungslauf bricht mit Zeitüberschreitung ab, nichts geschrieben |
| 00:53 | Vollsicherung fertig, 82 Partitionen, 0 Fehler |
| 01:14 | 42 Teile vorbereitet und nachgerechnet |
| 01:22 bis 01:32 | EMUI 9.1 geschrieben, alle 42 Teile zurückgelesen |
| 01:32 | Erster Start zeigt „Your device has been unlocked“ |
| 01:36 | `unlocked` nach echtem Neustart bestätigt |
| 01:58 | LeaOS 21 geprüft und entpackt |
| 02:07 | LeaOS geschrieben, Start hängt |
| 02:23 | Datenabbild korrigiert und neu geschrieben |
| 02:26 | Einrichtung von LeaOS erscheint |

## Fehler, die uns unterwegs passiert sind

- Der ersten Vollsicherung fehlten drei Teile: die Haupttabelle, `frp` und `xloader_b`. Das Skript hatte gleiche Adressen in verschiedenen Speicherbereichen verwechselt. `09_flashen.ps1` holt sie nach, bevor es schreibt.
- Die Simulation fand zwei Fehler in `flashen.py`, bevor sie das Telefon treffen konnten: eine übersehene Zwischenmeldung bei `userdata` und zu große Übertragungen bei randvollen Partitionen.
- Das erste leere Datenabbild ließ LeaOS hängen.
- Der grüne Download-Knopf bei SourceForge lieferte ein ROM für ein anderes Modell.

## Noch offen

- WLAN, SIM, Ton, Kameras, Bluetooth, GPS und Fingerabdruck unter LeaOS testen.
- Rückweg am echten Gerät bestätigen.
- Weitere EML-Geräte. Wer es probiert, meldet sich bitte mit Modell, EMUI-Version und bereinigten Protokollen über [Issues](https://github.com/Oelmeyen/Huawei-P20/issues).
