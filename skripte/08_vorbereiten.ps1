# Holt die Partitionen aus dem Firmwarepaket und prueft sie. Braucht kein Telefon und schreibt nichts ins Telefon.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$py = 'python'; $pre = @()
if (Get-Command py -ErrorAction SilentlyContinue) { $py = 'py'; $pre = @('-3.11') }
Write-Host 'Die Firmware wird vorbereitet. Das dauert ein paar Minuten.'
& $py @($pre + @('-u','flashen.py','vorbereiten'))
Write-Host ''
Write-Host 'ENDE. Das Ergebnis steht in flashen.txt.'
