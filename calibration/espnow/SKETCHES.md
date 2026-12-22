# ESP-NOW test sketches: which file goes on which board

Two sketches and two helper scripts, all in `codes/experiment/`. Both sketches use only built-in libraries (no `libraries/` folder needed). Arduino IDE: core 3.x, board **Nologo ESP32C3 Super Mini**, `USB CDC On Boot: Enabled`, Serial 115200.

## Which sketch on which board

| Board | Role | Open this sketch | Set at the top (SETTINGS block) |
|---|---|---|---|
| **R** | Receiver | `codes/experiment/espnow_test_receiver/espnow_test_receiver.ino` | `CHANNEL`; `NODE_MACS` (boards 1 to 4); `START_BROADCAST` |
| **1** | Ambient node | `codes/experiment/espnow_test_sender/espnow_test_sender.ino` | `NODE_ID 0`; `RECEIVER_MAC` = R's MAC; `TEST_MODE`; `START_MODE`; `SEND_DATA` |
| **2** | Current node | same sender sketch | same settings |
| **3** | Vibration node | same sender sketch | same settings |
| **4** | Airflow node | same sender sketch | same settings |

One sender sketch serves all four nodes. With `NODE_ID 0` (default) the board picks its number from its MAC (`BOARD_MACS` in the sketch), so no edit is needed between boards. The number sets that node's planned packet size and rate (table below). Keep `espnow_proto.h` identical in both folders (it is a copy). Since T1 the nodes use 8.5 dBm (`TX_POWER`).

## Order of setup

1. Flash the **receiver** on R. Open Serial: the first line is `BOOT,R,<MAC>,...`. Write R's MAC down.
2. In the sender sketch set `RECEIVER_MAC` to R's MAC (as `0xAA, 0xBB, ...`).
3. Flash the sender on each node and check its `BOOT,<number>,<MAC>` line against the board's label. For a new board, add its MAC to `BOARD_MACS` (or set `NODE_ID` 1 to 4).
4. Put boards 1 to 4's MACs into `NODE_MACS` in the receiver sketch and reflash R. This is needed for the T1b command test and for unicast START; broadcast START works without it.

The sender prints `ERR,set RECEIVER_MAC...` until `RECEIVER_MAC` is set.

## Traffic each node sends (fake counters, `TEST_MODE TEST_PLANNED`)

| Node | Packet | Packets per second | Sample rate it stands for |
|---|---|---|---|
| 1 ambient | 93 bytes (10 samples × 2 values × 4 bytes) | 1 | 10 Hz |
| 2 current | 53 bytes (10 × 1 × 4) | 1 | 10 Hz |
| 3 vibration | 163 bytes (25 × 3 × 2) | 4 | 100 Hz |
| 4 airflow | 53 bytes (10 × 1 × 4) | 1 | 10 Hz |

Every "reading" is the sample counter, so row k of a built file must hold value k.

## T4a with the logger (2026-12-17)

See `T4_multi_rate_one_line.md`. The sender file is now set to `START_MODE 1`; set it back to 0 to repeat T1 to T3. The receiver ends each `D` line with the payload in hex.

## Real ambient node (2026-12-18)

`codes/experiment/ambient_node/ambient_node.ino` replaces the test sender on board 1 (BME280 + three probes, raw values). It needs `RECEIVER_MAC` as in the test sender and the libraries in `codes/experiment/libraries`. Before START it prints `LIVE,T..,RH..,A..,B..,C..` every 2 s for a bench check. Run the logger **without** `--t4a` (the values are not counters).

## Real vibration node (2026-12-18)

`codes/experiment/vibration_node/vibration_node.ino` replaces the test sender on board 3 (MPU6500, 100 Hz, raw counts, +-4 g, 41 Hz filter, same as `mpu6050_offset`). Set `RECEIVER_MAC` as before. Check the `BOOT` line says `mpu1` and `MPU,who0x70,filter0x03,ready1`. Before START it prints `LIVE,ax..,ay..,az..` every 2 s (X should read about +8192 counts when mounted +X up). The `DONE` line shows `max_late_us`, the worst lateness of the 10 ms timer.

## Real airflow node (2026-12-18)

`codes/experiment/airflow_node/airflow_node.ino` replaces the test sender on board 4 (ZTS-3000-FSJT-V05 on GPIO3 through the 10k/10k divider, 10 Hz, raw m/s, no calibration). Set `RECEIVER_MAC` as before. Before START it prints `LIVE,speed_m_s..,sensor_V..` every 2 s: still cups should read near 0 and a fan should give a speed that agrees with `airflow_live`. Flag bit 0 in the packet means the pin went above 2.6 V (check the divider).

## Real current node (2026-12-18)

`codes/experiment/current_node/current_node.ino` replaces `current_wifi_test` on board 2: SCT-013 on GPIO1, 10 Hz raw amps (100 ms RMS), uploaded to the same `current_readings` table; no START command. Fill `secrets.h` (a copy already sits in the folder). Before logging it prints `LIVE,amps..,clipped..`; with no load it should read near 0. A window at the ADC limits is sent as null. Logger: `--sensor current`, or `--sensor espnow` for the three ESP-NOW nodes without it.

## Logger menu and the INVALID folder (2026-12-19)

`python trial_logger.py --port COM11 [--sensor ...]` menu: **Enter** start a trial, **c** check connections, **l** live readings, **a** send ABORT to all nodes, **u** undo the last trial, **r** refetch the last trial's current rows, **n** switch to the next unit, **q** quit. During a trial press **a** (or Ctrl+C) to abort it.
- Unit folders (2026-12-19): the logger first asks for `unit_id` (or `--unit-id AC-07`) and saves everything in `<data folder>/<unit_id>/`, with that unit's own `INVALID/` inside it. If the unit already has trials from an earlier session, it lists them by visit/phase/fault (valid and invalid counts, dates) and asks whether to continue the last visit or start the next one; after each complete trial it prints "n of 20 valid" (10 for an injection phase). Test runs (`--t4a`, `--sensor`) without `--unit-id` still use the plain data folder.
- Incomplete, aborted or undone trials are moved to `INVALID/` next to the data (`experiment/data/INVALID/` or `real_data_tests/<sensor>/INVALID/`) with `invalid_reason`, `invalid_by` (auto or undo) in `metadata.json`. Nothing is deleted. `--keep-incomplete` leaves incomplete trials in place (for deliberate-failure tests).
- `c` and `--refetch` also find trials in `INVALID/`; a refetch that completes an automatically moved trial moves it back.
- If the receiver's USB cable is pulled, the logger saves what it collected, flags the trial and tries to reopen the port for 60 s. The data folder is created only when there is data (no empty folders).
- Warns when the laptop clock is more than 0.5 s from internet time.

## Settings per test

| Test | Receiver | Senders (`TEST_MODE`, `START_MODE`, `SEND_DATA`) | Command typed in the capture |
|---|---|---|---|
| T1a board as sender | as is | `TEST_T1A`, 0, 1; only the board under test powered | none |
| T1b commands and echo | `NODE_MACS` set | same as T1a, no reflash | `-Send "c <node> 300"` |
| T2a planned traffic | as is | `TEST_PLANNED`, 0, 1; all four nodes powered together | none |
| T2b double load | as is | `TEST_DOUBLE`, 0, 1 | none |
| T2c maximum size | as is | `TEST_MAXSIZE`, 0, 1; board 3 only | none |
| T3 positions | as is | `TEST_T1A`, 0, 1 | none |
| T3 transmit power | as is | uncomment `TX_POWER` on the failing node | none |
| T4a fake data, trials | as is | `TEST_PLANNED`, **1**, 1, `TRIAL_SECONDS 60` | `-Send "s <trial>"` |
| T4b START spread | as is | same as T4a | `-Send "s <trial>"`, then summarise |
| T5 | as is | same as T4a (long run: `TRIAL_SECONDS 600`) | `-Send "s <trial>"` |

The channel check in T3 means changing `CHANNEL` on **both** the receiver and the sender and reflashing both.

## Capturing and summarising

Close the Arduino Serial Monitor first; only one program can open the port.

```powershell
cd "D:\School\00 Projects\thesis\codes\experiment\espnow_test_receiver"
.\capture_espnow.ps1 -Label T1a_board1 -Seconds 60
.\capture_espnow.ps1 -Label T1b_board1 -Seconds 40 -Send "c 1 300"
.\capture_espnow.ps1 -Label T4a_trial01 -Seconds 70 -Send "s 1"
python summarize_espnow.py "..\..\..\calibration\espnow\results_20261216\T1a_board1_1013.csv"
```

- The default port is `COM11`; change with `-Port COMx`.
- Files go to `calibration/espnow/results_20261216/` as `<label>_<hhmm>.csv`.
- The summary prints, per node: received, missing, duplicates, out of order, RSSI mean/min/max (T1, T2, T3); echoes and round-trip time (T1b); the START spread (T4b). It copies straight into the record sheets.

Typed commands in the capture (receiver): `c <node> <n>` numbered commands, `s <trial>` START, `a` ABORT, `r` reset counters, `h` settings. You can also type them in the Serial Monitor when not capturing.

## What the receiver and capture show live

- `N,...` per node every 5 s: received, missing, duplicates, out of order, RSSI average, min, max.
- `Q,...` the receiver's queue high-water mark and drops. A non-zero drop count means the receiver is too slow.
- Senders print `STAT,...` every 5 s (sent, ok, fail): `fail` is the send-callback failure count to record.

## Limits of these sketches

- They send counters, not sensor data. They are for T1 to T5 only; the real node firmware comes later.
- The receiver counts missing packets from sequence gaps, so packets lost before the first or after the last one received are not counted. Use the sender's `sent` figure to cross-check.
- Broadcast START has no retries. If a node does not answer with an `A,...` line, send `s <trial>` again with a **new** trial number.
- T4b measures START acknowledgements only; the physical event check and clock drift need the logger builder and the real sensors.
- Both sketches compile for the Nologo ESP32C3 Super Mini with core 3.3.12 (`arduino-cli`). They have not been run on the boards yet, so expect to fix small things on the first flash.
