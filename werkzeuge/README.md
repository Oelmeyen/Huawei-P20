# Werkzeuge

Nur nötig, wenn du das leere Datenabbild `skripte/rom/userdata_leer.img` selbst nachbauen willst. Läuft unter Linux mit Python 3 und f2fs-tools 1.16.0, die Befehle stehen in der [Technik](../docs/TECHNIK.md#das-leere-datenabbild).

| Datei | Aufgabe |
| --- | --- |
| `merker_setzen.py` | Merker im F2FS-Checkpoint auf `0x5` setzen, wie im Original von Huawei |
| `f2fs_checkpoint.py` | Superblock und Checkpoints anzeigen, Prüfsummen kontrollieren |
| `sparse_bauen.py` | Rohabbild in ein kleines Sparse-Abbild umwandeln |
