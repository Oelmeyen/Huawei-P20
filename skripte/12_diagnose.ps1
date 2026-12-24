# Schaut nach, wo der Start von LeaOS haengt. Liest nur, schreibt nichts ins Telefon.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$log = Join-Path $here 'diagnose.txt'
Set-Content -Path $log -Encoding UTF8 -Value ('Start ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
function Note($t) { foreach ($s in @($t | Out-String -Width 400 -Stream)) { Write-Host $s; Add-Content -Path $log -Encoding UTF8 -Value $s } }
function Leise($t) { Add-Content -Path $log -Encoding UTF8 -Value @($t | Out-String -Width 400 -Stream) }
function Run($exe, [string[]]$list) { & $exe @list 2>&1 | ForEach-Object { "$_" } }
$adb = Join-Path $here 'platform-tools/adb.exe'; $fb = Join-Path $here 'platform-tools/fastboot.exe'
Write-Host 'Das P20 so lassen, wie es haengt, und per USB anschliessen. Schaue bis zu 60 Sekunden nach.' -ForegroundColor Yellow
$gesehen = @{}; $da = $false; $end = (Get-Date).AddSeconds(60)
while ((Get-Date) -lt $end) {
    foreach ($d in @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match 'VID_(12D1|18D1|0000)&PID' })) {
        if (-not $gesehen[$d.InstanceId]) { $gesehen[$d.InstanceId] = 1; Note ('USB ' + (Get-Date -Format 'HH:mm:ss') + ': ' + $d.FriendlyName + ' [' + ($d.InstanceId -replace '\\[^\\]*$','') + '] ' + $d.Status) }
    }
    $a = (Run $adb @('devices')) -match '\t(device|unauthorized|recovery|offline)$'
    if ($a) { Note ('ADB: ' + ($a -replace '^\S+','P20')); if ($a -match '\tdevice$') { $da = $true; break } }
    Start-Sleep -Seconds 3
}
if ($gesehen.Count -eq 0) { Note 'USB: kein Huawei-Geraet gesehen' }
if ($da) {
    Note 'ADB antwortet, Protokolle werden geholt...'
    foreach ($c in 'getprop | grep -iE "boot|crypto|vold|init.svc|build.version|selinux"','cat /proc/mounts','ls -l /data','dmesg','logcat -d -b all -t 4000') { Leise ('> ' + $c); Leise (Run $adb @('shell',$c)) }
} else { Note 'ADB antwortet nicht.' }
if ((Run $fb @('devices')) -match 'fastboot') { Note 'Telefon ist im Fastboot-Modus.' }
Note 'ENDE'
