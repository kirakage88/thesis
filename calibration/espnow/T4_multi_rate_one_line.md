# T4. Different rates into one line of data

**Purpose:** show that nodes with different sampling rates can be collected together and lined up on one time base.
**Needs:** T1 to T3 passed, the logger with the line builder, test or final sketches that send a START acknowledgement, all four nodes. T4c needs the real sensors.

## Rates under test

| Node | Rate | Arrives as |
|---|---|---|
| 3 vibration | 100 Hz | 4 packets per second of 25 samples |
| 2 current | 10 Hz | batches of 10 |
| 4 airflow | 10 Hz | batches of 10 |
| 1 ambient (BME280) | 10 Hz | batches of 10 |
| probes A, B, C | about 1 Hz (rate to be decided) | one value set per second |

## The line (proposed; confirm with the researchers)
One line per 100 ms step: `step, t_ms, temperature, RH, probe_A, probe_A_age_ms, probe_B, probe_B_age_ms, probe_C, probe_C_age_ms, current_rms, airflow, vib_rms_of_step, complete_ambient, complete_probes, complete_current, complete_airflow, complete_vibration`. The 100 Hz vibration samples stay in their own raw file. Raw files are not changed. Offsets and calibration are not applied here.

About 15 minutes: T4a 5 minutes, T4c 10 minutes. T4b uses the same trials (the drift run is shared with T5a).

## Before any T4 test (once)

1. Receiver sketch on R (`espnow_test_receiver`, `PRINT_PAYLOAD 1`). Open its Serial Monitor, note the MAC from `BOOT,R,...`, then close the monitor.
2. Sender sketch (`espnow_test_sender`, `START_MODE 1`, `TRIAL_SECONDS 60`, `TEST_PLANNED`, `RECEIVER_MAC` = R's MAC) on boards 1, 3 and 4. Board 2 runs `current_wifi_test` (fill `secrets.h`).
3. `codes/experiment/logger/supabase_secrets.json`: copy the example and fill in the Project URL and the **secret** key.
4. `python -m pip install pyserial`.
5. Power every node; wait about 30 s (board 2 needs time to join Wi-Fi and get the time).
6. Start the logger (R's port; `--t4a` for fake data): `python trial_logger.py --port COM11 --t4a`.
7. Type `c`. Every node must say OK. If one does not, fix it before going on (move it closer, check power, reflash).

## T4a. Fake data, no sensors (3 trials of 60 s)

1. Nodes within about 1 m of R (as in T2). Board 2 anywhere with Wi-Fi.
2. At the prompt press **Enter**. The logger sends START and counts packets for 60 s plus 5 s, then waits up to 90 s for the current node's rows.
3. Read the result. A good trial prints `ambient 600/600`, `current 600/600`, `vibration 6000/6000`, `airflow 600/600`, 0 wrong counter values, and `COMPLETE`.
4. Copy into the record sheet: samples per node, missing, duplicates removed, lines built (open `line.csv`, expect 600 data lines), complete or not, and the `START spread` line.
5. Repeat for trials 2 and 3. Every trial gets a new folder in `experiment/data/`; never reuse one.
6. If node 2 is the only incomplete one, wait a minute and run `python trial_logger.py --refetch <trial folder>`.
7. Pass: all three trials COMPLETE, 0 missing, 0 wrong counters, `line.csv` has 600 lines.
8. Optional rehearsal of the dropout check here: during a trial unplug node 3 for about 10 s. The trial must print INCOMPLETE. Then run another trial: it must be clean.

**Live readings (`l` at the prompt):** shows each node's latest reading about every 2 seconds, without starting a trial, until you press **Ctrl+C**. Ambient shows temperature, RH and the three probes; vibration shows the three axes in counts and g; airflow shows m/s; current shows the newest Supabase value. All values are raw (not calibrated). Use it to check a sensor before a trial: breathe on the BME280, tap the vibration node, spin the airflow cups. The nodes need the updated sketches, which put their latest reading in the reply to the connection check.

**After an incomplete trial, type `c`.** Each node that came up short also says why, from the report it sends back: it *failed to receive START*, *failed to send* (made packets the receiver never acknowledged), *restarted*, *stopped early*, or sent everything and the loss happened between the receiver and the laptop. The current node is checked from Supabase (no rows, restarted, partial, or late rows). Several nodes missing START at once points at the receiver. This needs the updated receiver and node sketches flashed (they now send a status report in the echo reply). The logger remembers the last incomplete trial even after a restart.

## T4s. Real data, one sensor at a time (close range)

Run after T4a, once a node has its real sketch. Same menu as before: **Enter** = start a trial, **c** = check connections (and explain a failed trial), **l** = live readings, **q** = quit. No trial questions are asked.

1. Flash the real sketch on that node (ambient is written; the others when their sketches exist). Power only that node and R, 1 m apart. For the current node you need only Wi-Fi: no receiver.
2. Start the logger for that sensor (R's port; the current node needs no port):

```powershell
python trial_logger.py --port COM11 --sensor ambient
python trial_logger.py --sensor current
```

(`--sensor` is `ambient`, `current`, `vibration` or `airflow`; `--sensor espnow` runs ambient + vibration + airflow together without the Wi-Fi node. Files go to `calibration/espnow/real_data_tests/<sensor>/`.)
3. Type `c`, then press **Enter** for a trial. The logger prints a summary of the real readings after the trial: mean, spread, min, max and invalid count per value.
4. Make the sensor see something it can report, and check the numbers make sense:
   - ambient: room temperature and RH about right; each probe within about 1 °C of the others in the same air; breathe on the BME280 and see RH rise.
   - current: no load near 0 A; a known load near the clamp meter's reading (raw, before calibration).
   - vibration: at rest about +9.8 m/s² on X (8192 counts per g on the up axis) and near 0 on the others (raw, before the offset correction); tap the table and see the spread jump.
   - airflow: still air near 0; a fan gives a speed (raw, before calibration).
5. Run 3 trials per sensor. **Pass:** each trial COMPLETE, 0 missing, 0 invalid readings, and the values behave as in step 4.

## T4d. All real sensors together, close range (3 trials)

After every sensor has passed T4s. All four real sketches, nodes within about 1 m of R, board 2 on Wi-Fi.
0. Optional first step, without the current node: `python trial_logger.py --port COM11 --sensor espnow` (3 trials, with the events below). Done 2026-12-19 for ambient + vibration + airflow at close range and at 5 m: all complete.
1. Start `python trial_logger.py --port COM11 --no-prompt`, type `c`: all OK.
2. Press **Enter** for 3 trials. Do the physical event (tap, load on, puff of air) at about 20 s in each, as in T4c, and note the clock.
3. **Pass:** all three COMPLETE, START spread under 50 ms, event differences as in T4c. Only then go to the field positions (T4c).

## T4b. Time alignment

### START spread (uses the T4a trials)
1. The logger prints `START spread: x ms` after every trial (and saves it as `start_spread_ms` in `metadata.json`). It is the gap between the first and last of nodes 1, 3 and 4 answering START.
2. Write it in the record sheet for each trial. Target under 50 ms (proposed). Node 2 has no START; it is aligned through internet time instead (the logger measures and records `clock_offset_ms`).
3. If the spread is high: repeat once, then try `START_BROADCAST 0` in the receiver (one message per node) and compare.

### Clock drift (from a 10-minute run, with T5a)
1. Set `TRIAL_SECONDS 600` on boards 1, 3, 4 and reflash. In PowerShell, from `codes/experiment/espnow_test_receiver`: `.\capture_espnow.ps1 -Label T4b_drift -Seconds 630 -Send "s 40"`.
2. Open the CSV. For each node take its first and last `D` line.
3. Node elapsed = `t_first_ms` (last) − `t_first_ms` (first). Receiver elapsed = (`arrival_us` last − `arrival_us` first) / 1000.
4. Difference (ms) = node − receiver. ppm = difference / receiver elapsed × 1,000,000. Fill the drift table. Set `TRIAL_SECONDS` back to 60.
5. Pass: a few ms over 60 s, which is about 50 ppm or less.

### Physical event check (needs the real sensors; see T4c)

## T4c. Real sensors, all rates, field positions (5 trials of 60 s)

**Unblocked 2026-12-19:** all four real node sketches exist (`ambient_node`, `current_node`, `vibration_node`, `airflow_node`). T4d (all four together at close range) was skipped by the researchers' decision; T4s passed for ambient, vibration, airflow and current, and the three ESP-NOW sensors passed together at close range and at 5 m. The current node needs Wi-Fi at the field position: if the site has none, use a phone hotspot placed near the node and put its name and password in `current_node/secrets.h` before flashing.

1. Nodes at their field positions from T3; receiver at the laptop spot. Start the logger without `--t4a`; answer the trial questions (Enter = blank is fine for a test). Type `c`: all OK.
2. **Trials 1 to 3 (with the event).** Press Enter to start. Do nothing for about 20 s. Then, all at once and with someone noting the clock: tap the table next to the vibration node once, switch the load on at the current clamp, and blow one short puff at the airflow sensor. Stay still for the rest of the trial.
3. After each trial find the event in the raw files in the trial folder, using the `t_ms` column:
   - `vibration.csv`: the row with the largest change in acceleration (the tap).
   - `current.csv`: the first row where the current jumps to its new level.
   - `airflow.csv`: the first row where the speed rises above its resting value.
4. Largest difference = latest event time − earliest. Write the three times and the difference in the table. Target under 50 ms (proposed). Note the limits: current is 100 ms per reading and the airflow output steps about every 2 s (confirmed 2026-12-19 in the field trials: after a puff it held 1.8 m/s for about 2 s, then stepped to 2.3), so those two cannot show better than that. If the difference is within one reading step, record that as the finding.
5. **Trial 4 (dropout check).** Start a trial; at about 20 s unplug one node (or carry it out of range) for about 10 s, then put it back. The logger must print INCOMPLETE and show missing samples for that node.
6. **Trial 5 (clean).** Run another trial with everything in place. It must be COMPLETE.
7. Check the same table as T4a for trials 1, 2, 3 and 5: counts complete, 0 missing, `line.csv` with 600 lines and all completeness columns 1.

## Record sheet

| Trial | Test | Vib samples | Ambient | Current | Airflow | Probes | Lines built | Missing | Duplicates | Complete? | START spread (ms) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | | | | |
| 2 | | | | | | | | | | | |
| 3 | | | | | | | | | | | |
| 4 | | | | | | | | | | | |
| 5 | | | | | | | | | | | |
| 6 | | | | | | | | | | | |
| 7 | | | | | | | | | | | |
| 8 | | | | | | | | | | | |

Drift:

| Node | Elapsed at node (ms) | Elapsed at receiver (ms) | Difference (ms) | ppm |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |
| 4 | | | | |

Physical event (t_ms in each node's file):

| Repeat | Vibration | Current | Airflow | Largest difference (ms) |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

## Pass / fail
- **Pass:** T4a and T4c: every trial except the dropout one complete with the counts above, 0 missing, completeness flags all true. START spread under 50 ms and event differences under 50 ms, or under 500 ms for node 2 (all proposed), the same on repeat. Drift small enough not to matter inside 60 s (a few ms).
- **Fail:** a count off by even one packet, or spreads above the target: check batch size, send stagger, queue depth, and the START method (unicast to each node vs broadcast). Repeat.

## Outcome (closed 2026-12-19)

**Passed:** T4a (fake data, 3 trials); T4s (each real sensor alone: ambient, vibration, airflow, current); the three ESP-NOW sensors together at close range and at 5 m (4 trials, all complete); field positions (4 complete trials: 60/240/60 packets, 600 current samples, 0 missing, 0 duplicates, START spread 7.5 to 10.4 ms); the dropout trial (`trial_20261219_030440`, airflow node unplugged: INCOMPLETE with `missing [4]`, as it should); a clean trial after it.

**Event alignment, hand-operated test (`experiment/data/trial_20261219_091143`, accepted by the researchers 2026-12-19):** current, vibration and airflow were all switched on, then off together by hand. Current rose at 2 s and dropped in one step at 45.2 s; vibration shaking began at 5 s and ended at 42.2 s; airflow rose at about 9 s and fell at 49.0 s (the cups coast down and the output holds each value about 2 s, so airflow lags and the airflow edge is not sharp). The current and vibration edges have opposite signs (current 3 s early on, 3 s late off), so they show hand timing, not a clock offset; the nodes agree to within a few seconds, well inside the 10-s windows. Not a millisecond measurement.

**Not measured, by the researchers' decision:** clock drift, and event alignment finer than a few seconds.
- Earlier field trials (event alignment, one event per trial): in the field trials the tap (vibration), load (current) and puff (airflow) were done one at a time, 6 to 25 s apart, so no common event exists. Each sensor responded within one 100 ms sample of its own event (tap 4,000 counts against 40 at rest; load 2.4 to 7.2 A in one window; puff 0.16 to 1.8 m/s in one sample). A hand-made event cannot show better than about 0.5 s, and the airflow output steps every 2 s, so the 50 ms target cannot be tested this way. Alignment rests on the START spread (about 8 ms, nodes 1, 3, 4) and the current node's internet-time offset, which the logger measures (about -0.78 s on the laptop clock) and corrects.
- Clock drift (10-minute run): not done. Crystal tolerance (about 50 ppm) gives about 3 ms over 60 s.

**Observations for the analysis:** the current node reads about 2.0 to 2.9 A with the load off at the field site (0.5 A on the bench), so check the baseline when applying its calibration. Vibration noise at rest is about 40 counts (0.005 g), and a tap shows as about 4,000 counts. Signal strength in the field was weak (-79 to -93 dBm for the ESP-NOW nodes) but no packet was lost.

## Decides
The line format, the START method, the real alignment error, and the loss rule (repeat any trial with a missing packet, or allow a small loss).
