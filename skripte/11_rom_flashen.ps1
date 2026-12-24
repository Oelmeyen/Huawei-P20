# Schreibt LeaOS 21 ueber den normalen Fastboot-Modus des entsperrten P20. Mit -Zurueck kommt EMUI 9.1 wieder drauf,
# mit -NurDaten werden nur Datenbereich und Cache neu geschrieben.
param([switch]$Zurueck, [switch]$NurDaten)
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$log = Join-Path $here 'rom_flash.txt'
Set-Content -Path $log -Encoding UTF8 -Value ('Start ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
function Note($t) { foreach ($s in @($t | Out-String -Width 250 -Stream)) { Write-Host $s; Add-Content -Path $log -Encoding UTF8 -Value $s } }
function Run($exe, [string[]]$list) { & $exe @list 2>&1 | ForEach-Object { "$_" } }
function Stopp($t) { Note ('STOPP: ' + $t); Note 'Telefon so lassen, nichts neu starten und in docs/HILFE.md nachsehen.'; Note 'ENDE (1)'; exit 1 }
$fb = Join-Path $here 'platform-tools/fastboot.exe'
$teile = Join-Path $here 'firmware/teile'; $rom = Join-Path $here 'rom'
if ($Zurueck) { $wort = 'EMUI'; $plan = @(@('userdata',(Join-Path $teile 'userdata.img')), @('cache',(Join-Path $teile 'cache.img')), @('system',(Join-Path $teile 'system.img'))) }
else { $wort = 'LEAOS'; $plan = @(@('userdata',(Join-Path $rom 'userdata_leer.img')), @('cache',(Join-Path $teile 'cache.img')), @('system',(Join-Path $rom 'system.img'))) }
if ($NurDaten) { $plan = @($plan[0], $plan[1]) }
foreach ($p in $plan) { if (-not (Test-Path $p[1])) { Stopp ('Datei fehlt: ' + $p[1]) } }

Write-Host 'P20 ausschalten, Leiser-Taste halten und dabei USB einstecken, bis der Fastboot-Bildschirm kommt.' -ForegroundColor Yellow
$end = (Get-Date).AddMinutes(30); $da = $false
while ((Get-Date) -lt $end) { if ((Run $fb @('devices')) -match 'fastboot') { $da = $true; break }; Start-Sleep -Seconds 2 }
if (-not $da) { Stopp 'Telefon in 30 Minuten nicht im Fastboot-Modus gesehen.' }
$modell = (Run $fb @('oem','get-product-model')) -join ' '; $info = (Run $fb @('oem','get-bootinfo')) -join ' '
Note ('Modell: ' + $modell); Note ('Bootloader: ' + $info)
if ($modell -notmatch 'EML-L29') { Stopp 'Das angeschlossene Telefon meldet sich nicht als EML-L29.' }
if ($info -notmatch '\bunlocked\b') { Stopp 'Bootloader ist nicht entsperrt.' }

Write-Host ''
Write-Host ('Ab jetzt wird geschrieben. Tippe ' + $wort + ' ein und druecke Enter. Alles andere bricht ab.') -ForegroundColor Yellow
if ((Read-Host).Trim() -ine $wort) { Note 'Abgebrochen, nichts geschrieben.'; Note 'ENDE (0)'; exit 0 }
foreach ($p in $plan) {
    Note ('== ' + $p[0] + ' ==')
    & $fb flash $p[0] $p[1] 2>&1 | ForEach-Object { Note "$_" }
    if ($LASTEXITCODE -ne 0) { Stopp ($p[0] + ' wurde nicht angenommen.') }
}
Note (Run $fb @('reboot'))
Write-Host 'GESCHAFFT. USB bitte dranlassen, der Start wird bis zu 10 Minuten beobachtet.' -ForegroundColor Green
$adb = Join-Path $here 'platform-tools/adb.exe'; $alt = ''; $t0 = Get-Date
while (((Get-Date) - $t0).TotalMinutes -lt 10) {
    $d = @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match '^USB\\VID_(12D1|18D1|0000)&PID' } | ForEach-Object { ($_.InstanceId -replace '\\[^\\]*$','') + ' ' + $_.FriendlyName } | Sort-Object -Unique)
    $a = @((Run $adb @('devices')) -match '\t\w+$' | ForEach-Object { 'adb ' + ($_ -replace '^\S+\s+','') })
    $jetzt = (@($d) + @($a)) -join ' | '; if (-not $jetzt) { $jetzt = 'nichts zu sehen' }
    if ($jetzt -ne $alt) { Note ((Get-Date -Format 'HH:mm:ss') + ' USB: ' + $jetzt); $alt = $jetzt }
    if ($a -match 'adb device') { $b = (Run $adb @('shell','getprop','sys.boot_completed')) -join ''; if ($b.Trim() -eq '1') { Note 'Android ist vollstaendig gestartet.'; break } }
    Start-Sleep -Seconds 3
}
Note 'ENDE (0)'
