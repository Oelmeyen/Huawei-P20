# Huawei P20 (EML-L29): Bootloader kostenlos entsperren und Android 14 installieren

Ein normales Huawei P20 mit EMUI 12 und gesperrtem Bootloader läuft jetzt mit LeaOS 21 (Android 14). Der Bootloader ist dauerhaft offen, gekostet hat es nichts. Hier stehen der komplette Weg, alle Skripte und die echten Protokolle dazu.

![Ablauf in vier Stufen](bilder/ablauf.svg)

> [!WARNING]
> Das Verfahren ist auf **genau einem Gerät** erprobt: EML-L29, C432 (Europa), Dual-SIM, EMUI 12.0.0.225. Das Telefon muss geöffnet und ein Kontakt auf der Platine überbrückt werden. Alle Daten gehen verloren, eine Garantie in der Regel auch, und bei einem Fehler kann das Gerät unbrauchbar werden. Nur am eigenen Telefon anwenden.

## In short (English)

Free, permanent bootloader unlock for the regular Huawei P20 (EML-L29, C432, Kirin 970) starting from EMUI 12, followed by LeaOS 21 (Android 14 GSI). It needs the hardware testpoint. The unlock record written by [k970unlock](https://github.com/nyvexis1/k970unlock) is ignored by the EMUI 12 bootloader, but accepted once EMUI 9.1.0.380 has been written through the factory loader. Tested on one device only. Not for the P20 Pro (CLT) or P20 Lite. The guide and script output are in German.

## Stand

| Was | Ergebnis | Beleg |
| --- | --- | --- |
| Bootloader | `unlocked`, auch nach echtem Neustart | [Protokoll](docs/protokolle/10_pruefen.txt) |
| EMUI 9.1.0.380 | 42 Teile geschrieben und zurückgelesen, startet | [Protokoll](docs/protokolle/08_flashen.txt) |
| LeaOS 21.0 (Android 14) | startet bis zur Einrichtung | [Protokoll](docs/protokolle/13_rom_flash_zweiter_start.txt) |
| WLAN, SIM, Ton, Kamera, Bluetooth, GPS, Fingerabdruck | noch nicht getestet | |
| Rückweg auf EMUI 9.1 oder EMUI 12 | nur in der Simulation geprüft | [Hilfe](docs/HILFE.md#rückweg) |

<p>
<img src="bilder/entsperrt_warnung.jpg" width="300" alt="Huawei P20 zeigt beim Start: Your device has been unlocked and can't be trusted">
</p>

*Der erste Start unter EMUI 9.1. Diese Warnung ist der sichtbare Beweis für den offenen Bootloader und erscheint ab jetzt bei jedem Start.*

## Passt das zu meinem Gerät?

| Gerät | Geht das hier? |
| --- | --- |
| P20 EML-L29, C432, EMUI 12.0.0.225 | Ja, genau so erprobt |
| P20 EML-L29 mit anderer EMUI-Version oder Region | Ungetestet. `09_flashen.ps1` bricht ab, wenn das Telefon nicht die neuere Speicheraufteilung mit `super` hat, erkennt aber nicht jede Version |
| P20 EML-L09 oder EML-AL00 | Ungetestet, die Firmware hier ist für das EML-L29 |
| P20 Pro (CLT), Mate 10 und Mate 10 Pro (ALP, BLA) | Nein. Gleicher Chip, aber andere Firmware und anderer Testpoint |
| P20 Lite (ANE) | Nein. Anderer Chip |

## Loslegen

1. [Anleitung](docs/ANLEITUNG.md) einmal ganz lesen, bevor du das Telefon öffnest.
2. Projekt [als ZIP laden](https://github.com/Oelmeyen/Huawei-P20/archive/refs/heads/main.zip) und in den Downloads-Ordner entpacken.
3. Im Ordner `skripte` mit `00_einrichten.ps1` anfangen.

Zu laden sind rund 6 GB. Sicherung und EMUI 9.1 dauerten bei uns je etwa zehn Minuten, LeaOS etwa eine. Die meiste Zeit brauchen das Öffnen des Telefons und der Testpoint.

## Inhalt

| Ort | Inhalt |
| --- | --- |
| [docs/ANLEITUNG.md](docs/ANLEITUNG.md) | Schritt für Schritt, mit erwarteter Ausgabe |
| [docs/HILFE.md](docs/HILFE.md) | Fehler, Ursachen, Lösungen und der Rückweg |
| [docs/TECHNIK.md](docs/TECHNIK.md) | Warum es funktioniert |
| [docs/VERLAUF.md](docs/VERLAUF.md) | Was wir versucht haben, auch die Sackgassen |
| [docs/protokolle](docs/protokolle) | Echte Protokolle, bereinigt um Seriennummer, Namen und Gerätewerte |
| [skripte](skripte) | Nummeriert in der Reihenfolge der Anleitung, mit Übersicht |
| [werkzeuge](werkzeuge) | Womit das leere Datenabbild gebaut wurde |

## Drei Dinge, die du danach nicht tun darfst

1. Den Bootloader wieder sperren. Mit fremdem System startet das P20 dann sehr wahrscheinlich nicht mehr.
2. In der eRecovery etwas wiederherstellen oder Huawei-Updates einspielen. Unter EMUI 12 ist der Unlock wirkungslos.
3. Den Ordner `skripte/backups` löschen oder weitergeben. Er ist der einzige Rückweg auf EMUI 12 und enthält Daten, die nur zu deinem Gerät gehören.

## Dank und Quellen

Ohne diese Projekte gäbe es den Weg nicht:

- [k970unlock](https://github.com/nyvexis1/k970unlock) von nyvexis1: der eigentliche Unlock für den Kirin 970, erprobt am P20 Pro. `skripte/k970unlock.py` ist eine leicht geänderte Fassung davon.
- [PotatoNV-crossplatform](https://github.com/mashed-potatoes/PotatoNV-crossplatform): die Übertragung der Loader über den Testpoint.
- [UnlockedHuaweiBootloader](https://github.com/werasik2aa/UnlockedHuaweiBootloader): Fundort der passenden Werks-Loader.
- [honor-play-a14-flash-guide](https://github.com/erha-erha/honor-play-a14-flash-guide) und [huawei-enjoy9plus-a14-flash-guide](https://github.com/erha-erha/huawei-enjoy9plus-a14-flash-guide): LeaOS auf demselben Chip und der Trick mit dem Treiber.
- [LeaOS](https://sourceforge.net/projects/altairfr-huawei/files/LeaOS-21.0/) von AltairFR und Iceows.
- [Testpoint-Foto von Passware](https://support.passware.com/hc/article_attachments/360098924234), in der Anleitung eingebunden und Vorlage für die Zeichnung.

Der Code steht unter der [MIT-Lizenz](LICENSE), Herkunft und Änderungen stehen in [NOTICE](NOTICE). Huawei, EMUI und HiSuite sind Marken von Huawei. Dieses Projekt hat mit Huawei nichts zu tun.
