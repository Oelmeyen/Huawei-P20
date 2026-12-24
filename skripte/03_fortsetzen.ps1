# Loader laeuft schon im RAM: Sicherung ziehen und Speicherstelle pruefen. Entsperrt NICHT, schreibt nichts ins Telefon.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$log = Join-Path $here 'fortsetzen.txt'
Set-Content -Path $log -Encoding UTF8 -Value ('Start ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
function Note($t) { Write-Host $t; Add-Content -Path $log -Encoding UTF8 -Value $t }
$py = 'python'; $pre = @()
if (Get-Command py -ErrorAction SilentlyContinue) { $py = 'py'; $pre = @('-3.11') }
& $py @($pre + @('-u','k970unlock.py','--resume','--dry-run','--wait','60')) 2>&1 | ForEach-Object { Note "$_" }
Get-ChildItem (Join-Path $here 'backups') -ErrorAction SilentlyContinue | ForEach-Object { Note ('{0}  {1} Bytes' -f $_.Name, $_.Length) }
Note 'FERTIG'
