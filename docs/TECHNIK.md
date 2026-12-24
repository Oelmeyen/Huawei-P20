# Technik

Was hier steht, ist gemessen oder aus dem Loader ausgelesen. Schlussfolgerungen sind als solche gekennzeichnet.

## Kurzfassung

1. Der Testpoint bringt den Kirin 970 in sein BootROM. Das nimmt von Huawei signierte Loader an und führt sie im Arbeitsspeicher aus.
2. Der Werks-Loader hat eine Funktion, die einen gültigen Unlock-Eintrag schreibt. k970unlock ruft sie auf.
3. Der Bootloader von EMUI 12 beachtet den Eintrag nicht, der von EMUI 9.1 schon.
4. Derselbe Werks-Loader kann den ganzen Speicher schreiben. Damit kommt EMUI 9.1 auf das Gerät, obwohl HiSuite keinen Rückweg anbietet.
5. Ab EMUI 9.1 ist der normale Fastboot-Modus offen und nimmt ein Android-14-Systemabbild an.

## USB-Kennungen

| Kennung | Bedeutung |
| --- | --- |
| `12D1:107E` | EMUI läuft, Dateiübertragung und ADB |
| `12D1:3609` | BootROM nach dem Testpoint, ohne Treiber `USB SER`, mit Treiber `HUAWEI USB COM 1.0` |
| `18D1:D00D` | Fastboot, sowohl Werks-Loader im RAM als auch Original-Bootloader |
| `12D1:103A` | LeaOS läuft |

Der Treiber aus HiSuite führt `3609` nicht in seiner Liste. `treiber/HwBind.cs` weist ihn dem Gerät über die Windows-Schnittstelle SetupAPI gezielt zu. Die Dateien und ihre Signatur bleiben unverändert, der Testsignatur-Modus ist nicht nötig.

## Der Unlock-Eintrag

Der Sperrstatus liegt in der Partition `oeminfo` als Eintrag `0x5d`. Laut k970unlock ist er mit einem Schlüssel berechnet, der im Chip steckt. Auf dem PC lässt er sich nicht fälschen, deshalb muss das Telefon ihn selbst schreiben.

Bei uns änderte der Unlock genau einen Block von 4 KB. Der neue Eintrag hatte dieselben 32 Byte Inhalt wie der alte. Vermutlich stand er schon seit einem früheren Versuch mit Kirin Tool im Gerät. Bewiesen ist das nicht.

### Warum EMUI 12 den Eintrag ignoriert

Beobachtet haben wir nur das Verhalten, nicht den Grund:

| Bootloader | Meldung bei vorhandenem Eintrag |
| --- | --- |
| Werks-Loader im RAM | `USER LockState: UNLOCKED` |
| EMUI 12.0.0.225 | `USER LockState: LOCKED` |
| EMUI 9.1.0.380 | `USER LockState: UNLOCKED` |

Zwischen der zweiten und der dritten Zeile wurde nicht neu entsperrt. Ein Update zurück auf EMUI 12 macht den Unlock also wieder wirkungslos.

## Speicheraufteilung

| | EMUI 12 | EMUI 9.1 |
| --- | --- | --- |
| Partitionen in der Haupttabelle | 70 | 64 |
| System | gemeinsam in `super` | getrennt: `system`, `vendor`, `product` |
| `userdata` ab | `0x1ed000000` | `0x1ed000000` |
| Gerätespezifische Bereiche | gleiche Adressen | gleiche Adressen |

Unterschiede gibt es erst ab `0x30000000`. Alle 21 gerätespezifischen Bereiche, darunter `nvme`, `oeminfo`, `modemnvm_factory` und `secure_storage`, liegen in beiden Versionen an derselben Stelle. `flashen.py` prüft das vor dem Schreiben und bricht sonst ab.

## Eigenheiten des Werks-Loaders

Wir haben den Loader aus dem RAM ausgelesen, zerlegt und in einer Simulation laufen lassen. 113 von 113 Partitionsadressen stimmten dort mit den Antworten des echten Telefons überein. Daraus stammen diese Regeln, nach denen `flashen.py` arbeitet:

- **Immer zurücklesen.** Schlägt eine Signaturprüfung fehl, meldet der Loader unter Umständen trotzdem `OKAY` und schreibt die Daten falsch.
- **Signierte Teile werden geteilt.** Die ersten 4 KB sind der Signaturkopf und landen in `vrl` und `vrl_backup`, nur der Rest in der Partition.
- **Größe begrenzen.** Höchstens 471.859.200 Byte pro Übertragung und nie mehr als die Partition groß ist.
- **Tabelle zuerst.** Nach `flash ptable` liest der Loader die Aufteilung neu ein. Erst dann stimmen die Adressen.
- **Startkette zuletzt.** `fastboot` und `xloader` kommen ganz am Ende.
- **Nebenwirkung bei `userdata`.** Der Loader ändert selbst einen Eintrag in `oeminfo` mit Angaben zur Verschlüsselung (`0xa7`). Der Unlock-Eintrag bleibt unberührt.

Nicht simulierbar waren die Signaturprüfung in der Hardware und der eigentliche Start.

## Rückstufungsschutz

Der xloader vom März 2022 auf dem Telefon, der xloader aus EMUI 9.1 vom Juni 2019 und der Werks-Loader vom Juni 2018 tragen denselben Zählerstand (ID 1, Version 2). Deshalb war zu erwarten, dass der Chip die ältere Startkette annimmt. Der Start von EMUI 9.1 hat das bestätigt. Für andere Firmwarestände gilt das nicht automatisch.

## Das leere Datenabbild

`skripte/rom/userdata_leer.img` ersetzt das Formatieren im Recovery. Es ist ein leeres F2FS mit dem Merkmal `encrypt`, passend zur Größe von `userdata` am EML-L29 (119.663.493.120 Byte).

| Fassung | Merker im Checkpoint | Ergebnis |
| --- | --- | --- |
| Erste | `0x185`, mit `NAT_BITS` und `TRIMMED` | LeaOS hängt auf der Warnung |
| Zweite, liegt bei | `0x5`, wie im Original von Huawei | LeaOS startet |

Zwischen beiden Versuchen wurden nur `userdata` und `cache` neu geschrieben, und nur das Datenabbild war ein anderes. Dass die Merker die Ursache waren, ist daher sehr wahrscheinlich, im Kernel nachgewiesen haben wir es nicht.

So wurde es unter Linux gebaut (f2fs-tools 1.16.0, im Ordner `werkzeuge`):

```bash
truncate -s 119663476736 ud.raw
mkfs.f2fs -f -O encrypt -w 4096 ud.raw
python3 merker_setzen.py ud.raw
python3 f2fs_checkpoint.py ud.raw
fsck.f2fs --dry-run ud.raw
python3 sparse_bauen.py ud.raw userdata_leer.img 119663493120
```

Die Prüfsumme fällt bei jedem Bau anders aus, weil mkfs eine neue Kennung vergibt. Aufbau und Größe sind gleich. Die beiliegende Datei hat die SHA-256 `2e37c8922310fc3a09f380f8b236b22fa92e020bbaa0f86380058b1b15ff7e92`.

## Was an den Skripten anders ist als beim echten Lauf

`flashen.py`, `sichern.py` und `k970unlock.py` sind unverändert die Dateien, mit denen das Gerät geflasht wurde. Für die Veröffentlichung geändert und danach nicht mehr am Telefon gelaufen:

- `00_einrichten.ps1` ist neu. Es holt, was wir damals von Hand zusammengesucht haben.
- `01_status.ps1` liest nur noch das Telefon aus, die Einrichtung ist ausgelagert.
- `09_flashen.ps1` verlangt zusätzlich ein in `status.txt` bestätigtes EML-L29.
- `06_firmware_pruefen.ps1` und `10_rom_vorbereiten.ps1` suchen die Downloads auch im Projektordner.
- `12_diagnose.ps1` ohne einen Vergleichsschritt, den nur wir brauchten.
- Texte einiger Meldungen, dazu zweistellige Nummern in den Dateinamen.
