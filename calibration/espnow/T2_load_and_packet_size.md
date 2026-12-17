# T2. Load and packet size (at 0.5 m)

**Purpose:** confirm the planned traffic fits before range matters.
**Place:** same room as T1, all five boards close together (0.5 to 1 m). **Needs:** T1 passed, all four node boards, sender sketch with fake payloads, capture script.

## Settings (fake payloads, no sensors)

| Node | Packet | Rate |
|---|---|---|
| 3 vibration | 163 bytes (header + 25 samples × 3 axes × 2 bytes) | 4 per second |
| 1 ambient, 2 current, 4 airflow | about 60 bytes | 1 per second each |
| probes (if sent separately) | about 20 bytes | 1 per second |

Channel 1, TX power 8.5 dBm (the value used since T1).

## Flashing
R needs no reflash. In the sender sketch leave `NODE_ID 0` (each board picks its own number from its MAC) and change only `TEST_MODE`. Check each upload's `BOOT` line: the number after `BOOT,` must match the board's label and `test` must be 1 (planned), 2 (double) or 3 (maximum size).

## Procedure

About 15 minutes of runs, plus flashing. Put the four nodes 0.5 to 1 m from R, not touching each other, antennas the same way. Power all four first, then start the capture (no START command is needed). The capture resets R's counters by itself. Run the commands from `codes/experiment/espnow_test_receiver`; change `COM8` to R's port.

### T2a, planned traffic (5 min): `TEST_PLANNED` on all four
```powershell
.\capture_espnow.ps1 -Label T2a -Seconds 300 -Port COM8
```
Expected packets per second: node 1 = 1, node 2 = 1, node 3 = 4, node 4 = 1.

### T2b, double load (2 min): `TEST_DOUBLE` on all four
```powershell
.\capture_espnow.ps1 -Label T2b -Seconds 120 -Port COM8
```
Expected: node 1 = 2, node 2 = 2, node 3 = 8, node 4 = 2.

### T2c, maximum size (1 min): `TEST_MAXSIZE` on board 3 only, others off
```powershell
.\capture_espnow.ps1 -Label T2c -Seconds 60 -Port COM8
```
Expected: node 3 = 20 packets per second of 250 bytes.

### After each run
```powershell
python summarize_espnow.py (Get-ChildItem ..\..\..\calibration\espnow\results_20261216\T2*.csv | Sort-Object LastWriteTime | Select-Object -Last 1).FullName
```
Copy `received`, `missing`, `dup`, `ooo`, `rssi_mean`, `pkt_per_s` and the receiver queue line into the sheet. A node with no row sent nothing.

## Record sheet

| Run | Node | Sent | Received | Missing | Duplicates | Out of order | RSSI mean | Send failures (USB only) | Queue high-water | Pass? |
|---|---|---|---|---|---|---|---|---|---|---|
| T2a | 1 | 301 | 301 | 0 | 0 | 0 | -66.5 | n/a | 1 | yes |
| T2a | 2 | 300 | 300 | 0 | 0 | 0 | -80.9 | n/a | 1 | yes |
| T2a | 3 | 1203 | 1203 | 0 | 0 | 27 | -70.7 | n/a | 1 | yes |
| T2a | 4 | 301 | 301 | 0 | 0 | 0 | -70.2 | n/a | 1 | yes |
| T2b | 1 | 241 | 241 | 0 | 0 | 0 | -69.5 | n/a | 2 | yes |
| T2b | 2 | 241 | 241 | 0 | 1 | 0 | -67.0 | n/a | 2 | yes |
| T2b | 3 | 963 | 963 | 0 | 0 | 0 | -71.2 | n/a | 2 | yes |
| T2b | 4 | 241 | 241 | 0 | 0 | 0 | -73.0 | n/a | 2 | yes |
| T2c | 3 | 1207 | 1207 | 0 | 0 | 0 | -70.0 | n/a | 1 | yes |

Run 2026-12-17 at 8.5 dBm, boards under 1 m from R. Files: `results_20261216/T2a_1501.csv`, `T2b_1518.csv`, `T2c_1524.csv`. No packets dropped by R in any run. Node 2 averaged -80.9 dBm in T2a and -67.0 dBm in T2b (position).

## Pass / fail
- **Pass:** 0 missing at the planned rate (T2a); under 0.1 % missing at double rate (T2b, proposed); T2c packets all arrive; the laptop shows no lost serial lines; the queue never fills.
- **If the queue fills:** enlarge it or print fewer characters per line, then repeat T2a.
- **If loss appears at the planned rate:** reduce batch size (fewer, bigger packets) or stagger node send times, then repeat.

## Decides
Packet sizes, batch sizes, queue depth, whether sends need staggering.
