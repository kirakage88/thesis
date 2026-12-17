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

About 15 minutes: T4a 5 minutes, T4c 10 minutes. T4b uses the same trials.

## T4a. Fake data, no sensors (3 trials of 60 s)

1. Flash the sketches in counter mode: each node sends a counter as its value, stamped with its own milliseconds since START.
2. Place the nodes close to R (as in T2).
3. In the logger, enter a trial id and send START. Wait 60 s plus a short tail. Repeat for 3 trials with a new trial id each time. Never reuse a folder.
4. For each trial check:

| Check | Expected |
|---|---|
| vibration raw file | 6,000 samples |
| ambient, current, airflow raw files | 600 samples each |
| probes file | about 60 samples |
| built file | 600 lines |
| counter in line k | equals the expected counter for step k |
| missing packets | 0 |
| duplicates removed | count, no duplicate rows left |
| out-of-order packets | placed in the correct step |

5. Record in the sheet below.

## T4b. Time alignment

### START spread
1. Each node answers START immediately with its local time; the receiver prints the arrival time of each answer.
2. Use the T4a trials. For each, spread = latest arrival − earliest arrival.
3. Record the spread.

### Clock drift (from T5a's 10-minute run, no extra time)
1. Use the T5a run.
2. For each node compare the node's elapsed time (from its timestamps) with the elapsed time at the receiver.
3. Record the difference in ms and in parts per million: `(node − receiver) / receiver × 1e6`.

### Physical event check (with real sensors, at the field positions)
1. Start a 60-s trial.
2. At about 20 s: tap the table next to the vibration node once, and at the same moment switch the load on at the current clamp, and give the airflow sensor a short puff (blow once). Say "now" aloud and tell one person to note the clock.
3. After the trial, find the event in each node's raw file (the vibration spike, the current step, the airflow rise) and write its `t_ms`.
4. Do this in each of the first 3 T4c trials. The differences between nodes are the real alignment error.
5. Temperature and RH are too slow for this; do not use them.

## T4c. Real sensors, all rates, field positions (5 trials of 60 s)
1. Real sensors on all four nodes, at the positions from T3.
2. Run 5 trials with START each time: trials 1 to 3 include the physical event, trial 4 is the dropout check, trial 5 is the clean trial after reconnecting.
3. Check the same table as T4a (counts, built file, completeness flags).
4. **Dropout check:** in trial 4, unplug or move one node away for about 10 s during the trial. The line's completeness flag for that node must drop and the trial must be marked incomplete. Reconnect the node and run trial 5: it must be clean.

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
- **Pass:** T4a and T4c: every trial except the dropout one complete with the counts above, 0 missing, completeness flags all true. START spread under 50 ms and event differences under 50 ms (both proposed), the same on repeat. Drift small enough not to matter inside 60 s (a few ms).
- **Fail:** a count off by even one packet, or spreads above the target: check batch size, send stagger, queue depth, and the START method (unicast to each node vs broadcast). Repeat.

## Decides
The line format, the START method, the real alignment error, and the loss rule (repeat any trial with a missing packet, or allow a small loss).
