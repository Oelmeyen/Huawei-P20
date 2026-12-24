# Schritt 2.
#   -Vorbereiten : Telefon bleibt ZU. Treiber bereitstellen, Fastboot-Verbindung testen, Sperrstatus lesen.
#   ohne Schalter: Telefon ist offen. Wartet auf den Testpoint-Modus, weist den Treiber zu, startet den Probelauf.
# Dieses Skript schreibt nichts dauerhaft ins Telefon. Es entsperrt NICHT.
param([switch]$Vorbereiten)

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$name = 'probelauf.txt'; if ($Vorbereiten) { $name = 'vorbereitung.txt' }
$log = Join-Path $here $name
Set-Content -Path $log -Encoding UTF8 -Value ('Start ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))

function Note($text) {
    foreach ($s in @($text | Out-String -Width 250 -Stream)) { Write-Host $s; Add-Content -Path $log -Encoding UTF8 -Value $s }
}
function Run($exe, [string[]]$list) { & $exe @list 2>&1 | ForEach-Object { "$_" } }
function Stopp($t) { Note ''; Note ('STOPP: ' + $t); Note 'Telefon so lassen, nichts neu starten und in docs/HILFE.md nachsehen.'; exit 1 }
function Tp { Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match 'VID_12D1&PID_3609' } | Select-Object -First 1 }

$id = [Security.Principal.WindowsIdentity]::GetCurrent()
if (-not (New-Object Security.Principal.WindowsPrincipal($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { Stopp 'PowerShell muss als Administrator laufen.' }
if (-not [Environment]::Is64BitProcess) { Stopp 'Bitte das normale 64-Bit-PowerShell benutzen.' }

$py = $null; $pre = @()
foreach ($try in @(@('py','-3.11'), @('py','-3'), @('python'))) {
    if (Get-Command $try[0] -ErrorAction SilentlyContinue) {
        $rest = @(); if ($try.Count -gt 1) { $rest = @($try[1]) }
        $out = Run $try[0] ($rest + @('-c', 'import struct;print(struct.calcsize(chr(80))*8)'))
        if ("$out".Trim() -eq '64') { $py = $try[0]; $pre = $rest; break }
    }
}
if (-not $py) { Stopp 'Kein 64-Bit-Python gefunden.' }

$hs = Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match '^(HiSuite|hdb)' }
if ($hs) { Note ('Hinweis: laeuft noch im Hintergrund: ' + (($hs | Select-Object -ExpandProperty ProcessName -Unique) -join ', ') + '. Bitte HiSuite beenden.') }

Note '== Treiber HUAWEI USB COM 1.0 =='
function Find-Inf { Get-ChildItem "$env:windir\INF\oem*.inf" -ErrorAction SilentlyContinue | Select-String -Pattern 'HUAWEI USB COM 1.0' -SimpleMatch -List | Select-Object -First 1 -ExpandProperty Path }
$inf = Find-Inf
if (-not $inf) {
    Note (Run "$env:windir\System32\pnputil.exe" @('/add-driver', (Join-Path $here 'treiber\hw_quser.inf')))
    $inf = Find-Inf
}
if (-not $inf) { Stopp 'Windows hat den Treiber nicht angenommen.' }
Note "bereit: $inf"
try { Add-Type -Path (Join-Path $here 'treiber\HwBind.cs'); Note ('Zuweisung bereit, Strukturen ' + [HwBind]::Sizes()) } catch { Stopp ('Hilfsprogramm nicht ladbar: ' + $_.Exception.Message) }

if ($Vorbereiten) {
    $adb = Join-Path $here 'platform-tools\adb.exe'; $fb = Join-Path $here 'platform-tools\fastboot.exe'
    Note '== Fastboot-Test =='
    $dev = Run $adb @('devices'); Note $dev
    if (-not ($dev -match '\sdevice$')) { Stopp 'Telefon nicht ueber ADB freigegeben.' }
    Note 'Telefon startet jetzt in den Fastboot-Modus...'
    Note (Run $adb @('reboot','bootloader'))
    $ok = $false
    for ($i = 0; $i -lt 60; $i++) { Start-Sleep -Seconds 1; if ((Run $fb @('devices')) -match 'fastboot') { $ok = $true; break } }
    if (-not $ok) {
        Note (Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match 'VID_18D1|VID_12D1' } | Select-Object Status, Class, FriendlyName, InstanceId | Format-Table -AutoSize -Wrap)
        Stopp 'Fastboot nicht erkannt. Zum Neustart die Ein/Aus-Taste ca. 15 Sekunden halten.'
    }
    Note (Run $fb @('devices'))
    Note (Run $fb @('oem','get-bootinfo'))
    Note (Run $fb @('oem','lock-state','info'))
    Note '== Sieht das Unlock-Tool das Geraet? =='
    Note (Run $py ($pre + @('-c', 'import k970unlock as k;print(k.wait_fastboot(10));f=k.FB();print(f.ep_out is not None, f.ep_in is not None)')))
    Note 'Telefon startet wieder normal...'
    Note (Run $fb @('reboot'))
    Note 'VORBEREITUNG FERTIG'
    exit 0
}

Note '== Warte auf Testpoint-Modus =='
Note 'Telefon ist AUS und abgesteckt. Testpoint mit Pinzette auf Masse halten, USB einstecken, nach 3 Sekunden Pinzette weg.'
Note 'Hoher Dreifachton = Testpoint erkannt. Tiefer Ton = Telefon hat normal gestartet, nochmal versuchen.'
$t = $null; $normal = $false; $end = (Get-Date).AddMinutes(60)
while (-not $t -and (Get-Date) -lt $end) {
    Start-Sleep -Milliseconds 400
    $alle = @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match '^USB\\VID_(12D1|18D1|0000)&PID' })
    $t = $alle | Where-Object { $_.InstanceId -match 'VID_12D1&PID_3609' } | Select-Object -First 1
    if ($t) { break }
    if ($alle.Count -gt 0 -and -not $normal) {
        $normal = $true
        Note ((Get-Date -Format 'HH:mm:ss') + ' kein Testpoint, gesehen: ' + (($alle | ForEach-Object { $_.FriendlyName + ' [' + $_.InstanceId + ']' }) -join ', '))
        try { [Console]::Beep(300,700) } catch {}
    }
    if ($alle.Count -eq 0 -and $normal) { $normal = $false; Note ((Get-Date -Format 'HH:mm:ss') + ' wieder abgesteckt, bereit fuer den naechsten Versuch') }
}
if (-not $t) { Stopp 'Kein Testpoint-Geraet gesehen (60 Minuten).' }
try { 1..3 | ForEach-Object { [Console]::Beep(1500,200) } } catch {}
Note ('ERKANNT. Pinzette weg, nichts mehr anfassen. ' + $t.Status + ' | ' + $t.Class + ' | ' + $t.FriendlyName)
Start-Sleep -Seconds 2
$t = Tp
if ($t -and ($t.Class -ne 'Ports' -or $t.Status -ne 'OK')) {
    try { Note ([HwBind]::Bind('VID_12D1&PID_3609', $inf, 'HUAWEI USB COM 1.0', '{4D36E978-E325-11CE-BFC1-08002BE10318}')) } catch { Stopp ('Treiberzuweisung: ' + $_.Exception.Message) }
}
$ok = $false
for ($i = 0; $i -lt 20; $i++) { $t = Tp; if ($t -and $t.Class -eq 'Ports' -and $t.Status -eq 'OK') { $ok = $true; break }; Start-Sleep -Seconds 1 }
if (-not $ok) { Stopp 'COM-Port nicht bereit.' }
Note ('COM-Port bereit: ' + $t.FriendlyName)

Note '== Probelauf (schreibt nichts ins Telefon) =='
& $py @($pre + @('-u','k970unlock.py','--dry-run','--wait','180')) 2>&1 | ForEach-Object { Note "$_" }
Note '== Sicherungen =='
Note (Get-ChildItem (Join-Path $here 'backups') -ErrorAction SilentlyContinue | Select-Object Name, Length | Format-Table -AutoSize)
Note 'PROBELAUF BEENDET'
