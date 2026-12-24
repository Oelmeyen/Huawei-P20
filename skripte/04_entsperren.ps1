# ENTSPERRT den Bootloader: laesst das Telefon genau einen Eintrag in OEMINFO schreiben (0x5d).
# Voraussetzung: Loader laeuft noch im RAM, Sicherung liegt in .\backups
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$log = Join-Path $here 'entsperren.txt'
Set-Content -Path $log -Encoding UTF8 -Value ('Start ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
function Note($t) { Write-Host $t; Add-Content -Path $log -Encoding UTF8 -Value $t }
$b = Get-ChildItem (Join-Path $here 'backups\oeminfo_*.bin') -ErrorAction SilentlyContinue | Where-Object { $_.Length -eq 67108864 }
if (-not $b) { Note 'STOPP: keine vollstaendige OEMINFO-Sicherung gefunden.'; exit 1 }
$a = Read-Host 'Bootloader jetzt dauerhaft entsperren? Zum Bestaetigen UNLOCK eintippen'
if ($a -cne 'UNLOCK') { Note 'Abgebrochen, nichts geschrieben.'; exit 0 }
$py = 'python'; $pre = @()
if (Get-Command py -ErrorAction SilentlyContinue) { $py = 'py'; $pre = @('-3.11') }
& $py @($pre + @('-u','k970unlock.py','unlock','--resume','--yes','--wait','60')) 2>&1 | ForEach-Object { Note "$_" }
Note 'FERTIG. Telefon noch NICHT abziehen. Oben muss stehen: the device wrote its own unlock record. Danach 05_pruefen.ps1 starten.'
