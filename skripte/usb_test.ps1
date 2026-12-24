# Zeigt 3 Minuten lang live an, was Windows am USB-Anschluss erkennt. Liest nur.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$log = Join-Path $here 'usb_test.txt'
Set-Content -Path $log -Encoding UTF8 -Value ('USB-Test ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
function Say($t) { $l = (Get-Date -Format 'HH:mm:ss') + '  ' + $t; Write-Host $l; Add-Content -Path $log -Encoding UTF8 -Value $l }
function Snap {
    $h = @{}
    Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue |
        Where-Object { $_.InstanceId -like 'USB*' -or $_.Class -eq 'WPD' -or $_.Class -eq 'Ports' } |
        ForEach-Object { $h[$_.InstanceId] = ('{0} | {1} | {2} | {3}' -f $_.Status, $_.Class, $_.FriendlyName, $_.InstanceId) }
    return $h
}
$old = Snap
Say 'Start. Jetzt Telefon abziehen, 5 Sekunden warten, wieder anstecken. Dann anderes Kabel oder anderen Port testen.'
foreach ($v in $old.Values) { if ($v -notlike 'OK*' -or $v -match 'VID_12D1|VID_18D1') { Say ('SCHON DA  ' + $v) } }
$end = (Get-Date).AddMinutes(3)
while ((Get-Date) -lt $end) {
    Start-Sleep -Milliseconds 700
    $new = Snap
    foreach ($k in $new.Keys) { if (-not $old.ContainsKey($k)) { Say ('NEU       ' + $new[$k]) } elseif ($old[$k] -ne $new[$k]) { Say ('GEAENDERT ' + $new[$k]) } }
    foreach ($k in $old.Keys) { if (-not $new.ContainsKey($k)) { Say ('WEG       ' + $old[$k]) } }
    if (($new.Keys -join ' ') -match 'VID_12D1' -and ($old.Keys -join ' ') -notmatch 'VID_12D1') { Say '>>> HUAWEI ERKANNT. Dieses Kabel und diesen Port behalten.' }
    $old = $new
}
Say 'Ende'
