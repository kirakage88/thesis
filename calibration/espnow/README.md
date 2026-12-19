# ESP-NOW tests: how to run them (2026-12-16)

Procedures for the tests in `documents/plans/2026-12-16_espnow_tests.md`. Follow them in order. Each file has the steps, a record sheet to fill in, and the pass/fail rule.

| File | Test | Time | Minimum? |
|---|---|---|---|
| `T1_board_check.md` | Every board, one at a time | about 15 min | yes |
| `T2_load_and_packet_size.md` | Planned and double traffic, 250-byte packets | about 15 min | yes |
| `T3_range_and_placement.md` | Real positions, inside and outside the room (20 m or more), channel check | about 15 min | yes |
| `T4_multi_rate_one_line.md` | Different rates into one line of data | about 15 min | after the logger exists |
| `T5_endurance_and_failure.md` | Reboot, unplug, out of range, ABORT (ten-minute run dropped 2026-12-19) | about 10 min | after T4 |

Times are for the test runs only; flashing and setup are extra (shortened 2026-12-17).

If time runs short, T1 to T3 are the minimum. They decide the channel, the receiver position and whether the current node needs a different mount.

## Before you start

The test sketches, capture script and summary script are written. See `SKETCHES.md` for which sketch goes on which board, the settings for each test, and the capture commands.

- Receiver sketch: `codes/experiment/espnow_test_receiver/` (board R).
- Sender sketch: `codes/experiment/espnow_test_sender/` (boards 1 to 4, change `NODE_ID`).
- Capture and summary: `capture_espnow.ps1` and `summarize_espnow.py` in the receiver folder.
- T4 and T5 also need the logger line builder (Option A), which does not exist yet. T4a and the START-spread part of T4b can run with these sketches alone.

Receiver line format: `D,node,trial,seq,arrival_us,rssi,len,t_first_ms,count`. Missing packets are gaps in `seq` per node.

## Equipment (bring all)

- 5 ESP32-C3 Super Mini boards, labelled R, 1, 2, 3, 4 (R = receiver; 1 ambient, 2 current, 3 vibration, 4 airflow). A spare if available.
- USB cables (data, not charge-only) and a USB extension, about 5 m, if you have one.
- Batteries for the nodes (3.7 V cell or power bank), and the enclosures as used in the field.
- Laptop with Arduino IDE (core 3.x, `USB CDC On Boot: Enabled`) and the Python `.venv`.
- Tape measure, masking tape, pen, and this folder printed or open on a phone.
- A phone for a Wi-Fi scan app (shows nearby networks and channels).
- For T4: a small appliance for the current clamp (one of the 800 W to 1,500 W loads).

## Safety

- **Do not open the electrical panel.** The panel is mains wiring. Mount the current node on the wall or a bracket beside it, outside the box. For the "inside a metal box" case use a spare closed metal box or cabinet, not a live panel. If a technician is present and says it is safe, follow them.
- Keep the SCT-013 and any clamp on insulated cords only.
- Do not leave batteries or nodes on hot surfaces (the indoor unit coil or the heater).

## Settings used unless a test says otherwise

| Setting | Value |
|---|---|
| Wi-Fi mode | station, never connected to a network |
| Channel | 1 (changed only in T3 channel check) |
| Power save | off |
| TX power | default |
| Serial | 115200 |
| Board ids | R, 1, 2, 3, 4 |

## Record keeping

- One results folder: `calibration/espnow/results_20261216/`. One CSV per run, named `<test>_<detail>_<time>.csv`, for example `T1a_board1_1013.csv`.
- At the top of every run write: date, time, test, board ids, positions, channel, packet size, rate, duration, TX power, who ran it.
- Counts to record every run: sent, received, missing, duplicates, out of order, RSSI mean, min, max, send failures (from the sender).
- Never put results in `documents/notes/`.

## Order for the day

1. Setup, MAC list, channel scan (15 min).
2. T1 (15 min).
3. T2 (15 min).
4. T3, starting with the panel position (15 min).
5. T4 and T5 only if the logger and sensors are ready.

## Channel scan (do once, before T1)

1. At the test site, open the phone's Wi-Fi scan app.
2. Write down every network and its channel (2.4 GHz only).
3. Mark which of channels 1, 6 and 11 has the most networks. Note the time of day.
4. Fill `results_20261216/channel_scan.csv`: `time, location, channel, networks_count, strongest_dbm`.
