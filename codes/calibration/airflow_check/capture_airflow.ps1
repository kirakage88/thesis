# Captures 100 samples from airflow_check.ino and saves them to <repo>/calibration/airflow/checks/.
# Close the Arduino Serial Monitor first (only one program can use the port).
# Usage: .\capture_airflow.ps1            (type s then Enter to start)
#        .\capture_airflow.ps1 -Now       (start immediately)
param(
    [string]$Port = "COM11",
    [switch]$Now
)
$ErrorActionPreference = "Stop"

if (-not $Now) {
    while ((Read-Host "Type s then Enter to capture") -ne "s") { }
}

$outDir = Join-Path $PSScriptRoot "..\..\..\calibration\airflow\checks"
$outFile = Join-Path (Resolve-Path $outDir) ("airflow_raw_{0:yyyyMMdd_HHmmss}.csv" -f (Get-Date))

$serial = New-Object System.IO.Ports.SerialPort($Port, 115200)
$serial.NewLine = "`n"
$serial.ReadTimeout = 5000
$serial.DtrEnable = $true
$rows = New-Object System.Collections.Generic.List[string]
try {
    $serial.Open()
    Start-Sleep -Milliseconds 1500
    $serial.DiscardInBuffer()
    $serial.Write("s")
    Write-Host "Capturing for 10 s..."

    $started = $false
    while ($true) {
        $line = $serial.ReadLine().Trim()
        if ($line.StartsWith("t_ms,")) { $started = $true; $rows.Add($line); continue }
        if (-not $started) { continue }
        if ($line -eq "END") { break }
        $rows.Add($line)
    }
}
finally {
    $serial.Close()
}

[System.IO.File]::WriteAllLines($outFile, $rows)
Write-Host ("Saved {0} samples to {1}" -f ($rows.Count - 1), $outFile)
