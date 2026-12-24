# Wartet auf den Download der EMUI-9.1-Firmware (ZIP oder RAR) und prueft sie. Flasht nichts, braucht kein Telefon.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$py = 'python'; $pre = @()
if (Get-Command py -ErrorAction SilentlyContinue) { $py = 'py'; $pre = @('-3.11') }
$env:PYTHONIOENCODING = 'utf-8'
& $py @($pre + @('-u','firmware_pruefen.py') + $args)
Write-Host ''
Write-Host 'Fertig. Das Ergebnis steht in firmware.txt.'
