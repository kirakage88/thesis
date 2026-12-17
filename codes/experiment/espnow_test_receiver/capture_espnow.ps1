# Saves the receiver's serial lines to <repo>/calibration/espnow/results_20261216/<label>_<hhmm>.csv.
# Close the Arduino Serial Monitor first (only one program can use the port).
# Usage: .\capture_espnow.ps1 -Label T1a_board1 -Seconds 120
#        .\capture_espnow.ps1 -Label T1b_board1 -Seconds 110 -Send "c 1 1000"
#        .\capture_espnow.ps1 -Label T4a_trial01 -Seconds 70 -Send "s 1"
param(
    [Parameter(Mandatory = $true)][string]$Label,
    [Parameter(Mandatory = $true)][int]$Seconds,
    [string]$Port = "COM11",
    [string]$Send = "",
    [string]$Folder = "results_20261216"
)
$ErrorActionPreference = "Stop"

$outDir = Join-Path $PSScriptRoot "..\..\..\calibration\espnow\$Folder"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$outFile = Join-Path (Resolve-Path $outDir) ("{0}_{1:HHmm}.csv" -f $Label, (Get-Date))

$serial = New-Object System.IO.Ports.SerialPort($Port, 115200)
$serial.NewLine = "`n"
$serial.ReadTimeout = 500
$serial.DtrEnable = $true
$rows = New-Object System.Collections.Generic.List[string]
$rows.Add("# label=$Label date=$(Get-Date -Format s) seconds=$Seconds send=$Send")
try {
    $serial.Open()
    Start-Sleep -Milliseconds 1500
    $serial.DiscardInBuffer()
    $serial.Write("r`n")  # reset R's counters so the live numbers belong to this run only
    Start-Sleep -Milliseconds 300
    if ($Send -ne "") { $serial.Write($Send + "`n") }
    Write-Host "Capturing $Seconds s to $outFile"
    $end = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $end) {
        try { $line = $serial.ReadLine().Trim() } catch [System.TimeoutException] { continue }
        if ($line -eq "") { continue }
        $rows.Add($line)
        if ($line.StartsWith("N,") -or $line.StartsWith("Q,") -or $line.StartsWith("TX,") -or $line.StartsWith("ERR")) { Write-Host $line }
    }
}
finally {
    $serial.Close()
}
[System.IO.File]::WriteAllLines($outFile, $rows)
Write-Host ("Saved {0} lines to {1}" -f $rows.Count, $outFile)
Write-Host "Summary: python summarize_espnow.py `"$outFile`""
