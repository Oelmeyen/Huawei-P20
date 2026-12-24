# Schritt 1: Telefon bei laufendem Android auslesen. Vorher 00_einrichten.ps1 ausfuehren.
# Schreibt NICHTS ins Telefon und startet es nicht neu.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$log = Join-Path $here 'status.txt'
Set-Content -Path $log -Encoding UTF8 -Value ('Status ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))

function Note($text) {
    $s = ($text | Out-String -Width 250).TrimEnd()
    Write-Host $s
    Add-Content -Path $log -Encoding UTF8 -Value $s
}
function Run($exe, [string[]]$list) { & $exe @list 2>&1 | ForEach-Object { "$_" } }

Note '== Geraete laut Windows =='
Note (Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue |
    Where-Object { $_.InstanceId -match 'VID_12D1|VID_18D1' -or $_.FriendlyName -match 'huawei|android|USB SER|EML' -or $_.Class -eq 'WPD' -or ($_.InstanceId -like 'USB*' -and $_.Status -ne 'OK') } |
    Select-Object Status, Class, FriendlyName, InstanceId | Format-Table -AutoSize -Wrap)

Note '== ADB und Fastboot =='
$pt = Join-Path $here 'platform-tools'
$adb = Join-Path $pt 'adb.exe'
if (Test-Path $adb) {
    $dev = Run $adb @('devices')
    Note $dev
    if ($dev -match '\sdevice$') {
        foreach ($p in 'ro.product.model','ro.build.display.id','ro.huawei.build.display.id','ro.comp.hl.product_base_version','ro.comp.hl.product_cust_version','ro.huawei.build.version.security_patch','ro.build.version.release','ro.build.version.emui','ro.build.version.security_patch','ro.boot.flash.locked','ro.boot.verifiedbootstate') {
            Note ('{0} = {1}' -f $p, ((Run $adb @('shell','getprop',$p)) -join ' '))
        }
        Note (Run $adb @('shell','dumpsys battery | grep level'))
    } else { Note 'Kein freigegebenes Telefon ueber ADB. USB-Debugging pruefen und Abfrage am Telefon bestaetigen.' }
    Note 'fastboot devices:'
    Note (Run (Join-Path $pt 'fastboot.exe') @('devices'))
} else { Note 'adb.exe nicht gefunden. Erst 00_einrichten.ps1 ausfuehren.' }

Note '== Treiber fuer Testpoint-Modus (12D1:3609) =='
$inf = Get-ChildItem "$env:windir\INF\oem*.inf" -ErrorAction SilentlyContinue | Select-String -Pattern 'VID_12D1&PID_3609' -SimpleMatch -List
if ($inf) { foreach ($i in $inf) { Note ('vorhanden: ' + $i.Path) } } else { Note 'nicht gefunden' }
Note 'Schon einmal angeschlossen:'
Note (Get-PnpDevice -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match 'VID_12D1&PID_3609|VID_18D1&PID_D00D' } | Select-Object Status, Class, FriendlyName, InstanceId | Format-Table -AutoSize -Wrap)

Write-Host ''
Write-Host "Fertig. Ergebnis: $log"
