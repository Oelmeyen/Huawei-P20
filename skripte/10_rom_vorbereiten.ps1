# Wartet auf den Download von LeaOS 21, prueft und entpackt ihn. Braucht kein Telefon und flasht nichts.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$py = 'python'; $pre = @()
if (Get-Command py -ErrorAction SilentlyContinue) { $py = 'py'; $pre = @('-3.11') }
& $py @($pre + @('-u','rom.py'))
Write-Host ''
Write-Host 'ENDE. Das Ergebnis steht in rom.txt.'
