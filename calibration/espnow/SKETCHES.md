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
