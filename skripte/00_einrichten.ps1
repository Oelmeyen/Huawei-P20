# Schritt 0: Hilfsdateien holen und pruefen. Spricht nicht mit dem Telefon.
# Dieses Projekt enthaelt absichtlich keine fremden Programme. Sie kommen hier aus festen Quellen und werden gegen Pruefsummen geprueft.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$log = Join-Path $here 'einrichten.txt'
Set-Content -Path $log -Encoding UTF8 -Value ('Start ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
$fehler = 0
function Note($t) { foreach ($s in @($t | Out-String -Width 250 -Stream)) { Write-Host $s; Add-Content -Path $log -Encoding UTF8 -Value $s } }
function Run($exe, [string[]]$list) { & $exe @list 2>&1 | ForEach-Object { "$_" } }
function Fehler($t) { Note ('FEHLER: ' + $t); $script:fehler++ }
function Lade($url, $ziel, $sha) {
    if ((Test-Path $ziel) -and $sha -and (Get-FileHash $ziel -Algorithm SHA256).Hash -eq $sha) { Note ('schon da: ' + (Split-Path -Leaf $ziel)); return $true }
    try { Note ('Lade ' + $url); Invoke-WebRequest -Uri $url -OutFile $ziel -UseBasicParsing } catch { Fehler $_.Exception.Message; return $false }
    if ($sha -and (Get-FileHash $ziel -Algorithm SHA256).Hash -ne $sha) { Remove-Item $ziel; Fehler ('Pruefsumme falsch: ' + (Split-Path -Leaf $ziel)); return $false }
    return $true
}
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
$tmp = Join-Path $here '_download'; New-Item -ItemType Directory -Force -Path $tmp | Out-Null

Note '== Python =='
$py = $null; $pre = @()
foreach ($try in @(@('py','-3.11'), @('py','-3'), @('python'))) {
    if (Get-Command $try[0] -ErrorAction SilentlyContinue) {
        $rest = @(); if ($try.Count -gt 1) { $rest = @($try[1]) }
        $out = Run $try[0] ($rest + @('-c', 'import struct;print(struct.calcsize(chr(80))*8)'))
        if ("$out".Trim() -eq '64') { $py = $try[0]; $pre = $rest; break }
    }
}
if ($py) {
    Note (Run $py ($pre + @('--version')))
    Note (Run $py ($pre + @('-m','pip','install','--disable-pip-version-check','-r','requirements.txt')))
} else { Fehler 'Kein 64-Bit-Python gefunden. Python 3.11 von python.org installieren.' }

Note '== libusb =='
$null = Lade 'https://raw.githubusercontent.com/nyvexis1/k970unlock/d09f634a4f69238b1f29119755ade3930db21b63/libusb64.dll' (Join-Path $here 'libusb64.dll') 'E0CB1D0E8C20AE55C4E2F944D3136A2766EDE61A16551CC7562EAEDAE4BC13BC'

Note '== Werks-Loader hisi970 =='
$ldir = Join-Path $here 'bootloaders/hisi970'; $zip = Join-Path $tmp 'hisi970.zip'
if (Lade 'https://raw.githubusercontent.com/werasik2aa/UnlockedHuaweiBootloader/b16e50ec2d9be0f8b3064719d4935eef46c609f1/hisi970.zip' $zip '09184A39809F46B9E3D11D80CEAD3430743684574BF04D271D1DE88F44908DAC') {
    New-Item -ItemType Directory -Force -Path $ldir | Out-Null
    Expand-Archive -Path $zip -DestinationPath (Join-Path $tmp 'hisi970') -Force
    foreach ($n in 'xloader.img','uce.img','fastboot.img','manifest.xml') { Copy-Item (Join-Path $tmp "hisi970/$n") $ldir -Force }      # nvme.img aus dem ZIP bleibt absichtlich draussen
}
if ($py -and (Test-Path (Join-Path $ldir 'manifest.xml'))) {
    Note (Run $py ($pre + @('k970unlock.py','--check')))
    if ($LASTEXITCODE -ne 0) { Fehler 'Die Loader-Pruefung ist fehlgeschlagen.' }
}

Note '== ADB und Fastboot =='
if (-not (Test-Path (Join-Path $here 'platform-tools/fastboot.exe'))) {
    $pz = Join-Path $tmp 'platform-tools-latest-windows.zip'
    if (Lade 'https://dl.google.com/android/repository/platform-tools-latest-windows.zip' $pz $null) { Expand-Archive -Path $pz -DestinationPath $here -Force }
}
if (Test-Path (Join-Path $here 'platform-tools/fastboot.exe')) { Note 'bereit' } else { Fehler 'platform-tools fehlen' }

Note '== Treiber fuer den Testpoint-Modus (HUAWEI USB COM 1.0, kommt mit HiSuite) =='
$inf = Get-ChildItem "$env:windir\INF\oem*.inf" -ErrorAction SilentlyContinue | Select-String -Pattern 'HUAWEI USB COM 1.0' -SimpleMatch -List | Select-Object -First 1
if ($inf) { Note ('schon im System: ' + $inf.Path) }
else {
    $q = $null
    foreach ($o in ${env:ProgramFiles(x86)}, $env:ProgramFiles) {
        if (-not $q -and $o -and (Test-Path (Join-Path $o 'HiSuite'))) { $q = Get-ChildItem (Join-Path $o 'HiSuite') -Recurse -Filter 'hw_quser.inf' -ErrorAction SilentlyContinue | Where-Object { $_.DirectoryName -match 'X64$' } | Select-Object -First 1 }
    }
    if ($q) { Copy-Item (Join-Path $q.DirectoryName '*') (Join-Path $here 'treiber') -Force; Note 'aus HiSuite uebernommen, 02_probelauf.ps1 -Vorbereiten installiert ihn' }
    else { Fehler 'Nicht gefunden. HiSuite von Huawei installieren und dieses Skript noch einmal starten.' }
}

Note '== 7-Zip =='
if ((Test-Path "$env:ProgramFiles\7-Zip\7z.exe") -or (Test-Path "${env:ProgramFiles(x86)}\7-Zip\7z.exe") -or (Get-Command 7z -ErrorAction SilentlyContinue)) { Note 'bereit' } else { Fehler '7-Zip fehlt, von 7-zip.org installieren.' }

$frei = [math]::Round((Get-Item $here).PSDrive.Free / 1e9)
Note ('Freier Speicher: ' + $frei + ' GB, noetig sind etwa 40 GB'); if ($frei -lt 40) { Fehler 'Zu wenig Platz auf diesem Laufwerk.' }
Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
Write-Host ''
if ($fehler) { Note "NICHT FERTIG, $fehler Punkt(e) offen, siehe oben." } else { Note 'EINRICHTUNG FERTIG' }
