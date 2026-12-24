# Liest den Sperrstatus: zuerst im laufenden RAM-Loader, dann nach echtem Neustart im Original-Bootloader. Schreibt nichts.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$log = Join-Path $here 'pruefen.txt'
Set-Content -Path $log -Encoding UTF8 -Value ('Start ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
function Note($t) { foreach ($s in @($t | Out-String -Width 250 -Stream)) { Write-Host $s; Add-Content -Path $log -Encoding UTF8 -Value $s } }
function Run($exe, [string[]]$list) { & $exe @list 2>&1 | ForEach-Object { "$_" } }
$adb = Join-Path $here 'platform-tools\adb.exe'; $fb = Join-Path $here 'platform-tools\fastboot.exe'
function InFb { [bool]((Run $fb @('devices')) -match 'fastboot') }
function Lies($titel) {
    Note "== $titel =="
    Note (Run $fb @('oem','get-bootinfo'))
    Note (Run $fb @('oem','lock-state','info'))
}
if (InFb) {
    Lies 'Loader im RAM'
    Note 'Sauberer Neustart...'
    Note (Run $fb @('reboot'))
    for ($i = 0; $i -lt 30 -and (InFb); $i++) { Start-Sleep -Seconds 1 }
}
Write-Host ''
Write-Host 'JETZT: USB abziehen. Falls der Akku ab ist, wieder anstecken. Telefon normal einschalten.' -ForegroundColor Yellow
Write-Host 'Wenn Android laeuft: USB wieder anstecken und Display entsperren.' -ForegroundColor Yellow
Write-Host 'Falls das Telefon zurueckgesetzt wurde: ausschalten, Leiser-Taste halten und dabei USB einstecken.' -ForegroundColor Yellow
$end = (Get-Date).AddMinutes(30); $ok = $false; $gesendet = $false
while ((Get-Date) -lt $end) {
    if (InFb) { $ok = $true; break }
    if (-not $gesendet -and ((Run $adb @('devices')) -match '\sdevice$')) {
        Note '== Android laeuft =='
        foreach ($p in 'ro.boot.flash.locked','ro.boot.verifiedbootstate','ro.huawei.build.display.id') { Note ('{0} = {1}' -f $p, ((Run $adb @('shell','getprop',$p)) -join ' ')) }
        Note 'Starte in den Fastboot-Modus...'
        Note (Run $adb @('reboot','bootloader')); $gesendet = $true
    }
    Start-Sleep -Seconds 2
}
if (-not $ok) { Note 'STOPP: Telefon in 30 Minuten nicht gesehen.'; exit 1 }
Lies 'Original-Bootloader nach echtem Neustart'
Note (Run $fb @('reboot'))
Note 'FERTIG'
