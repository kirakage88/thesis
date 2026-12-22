# Plan: Pilot test

Date: 2026-12-19. Status: proposal for the researchers to edit. Items in [brackets] are to be decided. This is the "pilot run" the fault plan (`2026-12-07_fault_injection_F1_F3.md`) and the procedure plan (`2026-12-07_experimental_procedure_3_1_10.md`) call for before any counted data. Pilot data are **not analyzed for the hypotheses, not used for training, and kept apart from the real data**.

**Starting point (2026-12-19):** all four real node sketches and the logger passed T1 to T5 (`calibration/espnow/`). Not yet done: the sensors in place on a real unit, a full visit of back-to-back trials, the warm-up check, the fault checks, and the offline processing of one trial.

## Setup

- Logger: `python trial_logger.py --port COM11 --out "<repo>\experiment\pilot"` (a separate folder, so pilot trials never mix with `experiment/data`). Fill the unit and visit fields so the metadata is useful: unit_id `PILOT-1`, phase `pilot`.
- Same node placement as the real procedure (3.1.10.1): vibration node on the right side of the indoor unit seen facing it, airflow node 3 m straight out from the louver, ambient node [position to confirm], current sensor on the unit's insulated supply conductor by a technician, receiver within reach of the laptop.
- Operating condition: cooling, 20 °C, maximum fan, louver fixed with swing off, doors and windows closed.
- Fully charged batteries. Note the time each node was started, to measure battery life.
- A technician for anything near the electrical panel or the open indoor unit.

## P1. Healthy unit dry run (about 1 hour)

Goal: the whole chain works at the real site, on the real unit.
1. Mount the nodes, switch on, run `c`: all four must be OK. Note the RSSI of each (the current node's Wi-Fi at the panel is the known risk).
2. Run `l` and look at the live readings: temperature and RH plausible, probes A/B/C different where they should be (A = outlet, B = coil, C = inlet; the inlet reads warmer than the outlet when cooling), vibration gravity on Z about 1 g, airflow above zero while the unit blows, current near the unit's expected value.
3. Run the unit 5 minutes, then record **3 trials**. Check each is COMPLETE with no PROBLEM lines.
4. Look at the raw files of one trial by eye (a plot is enough): any flat line, clipping, spikes?

Pass: 3 of 3 trials complete, all channels plausible, every node answers in `c`.

## P2. Warm-up check (about 20 minutes)

Goal: is 5 minutes of warm-up enough (open item in the procedure plan)?
1. Switch the unit on from cold with the nodes already running in the logger.
2. Record a trial every 2 minutes for 12 minutes: at about 0, 2, 4, 6, 8, 10 min after switch-on. (Trials of 60 s; a short gap between them.)
3. For each trial compute the mean of the current, the outlet probe and the coil probe (a quick table).

Pass: current and coil temperature level off (change under [2 %] / [0.3 °C] between consecutive trials) by 5 minutes. If not, lengthen the warm-up and update 3.1.10.3 and 3.1.10.4.

## P3. Full visit, back to back (about 25 minutes)

Goal: the real routine of one visit works: 10 trials of 60 s.
1. After the warm-up, record 10 trials in a row with the logger, one Enter after another.
2. Time the whole thing (start to the last file), count incomplete trials and how often a repeat was needed. Use `u` if a trial was disturbed by a door, a person, etc.
3. Check `INVALID/` for what was moved and why.

Pass: 10 complete trials within [about 20 minutes], at most [1] repeat, no node dropped out. Note the battery level of every node at the end.

## P4. Offline processing of one trial (at the desk)

Goal: the raw files can be turned into window features before collection starts.
1. Apply the calibrations to one pilot trial: DS18B20 A/B/C, BME280 temperature and RH, SCT-013, airflow, MPU6500 offset (the values in `AGENTS.md`; airflow failed Table C, so use it uncalibrated and note that).
2. Cut it into six 10-s windows and compute the 20 features (3.1.6 list).
3. Check: no NaN, values in a plausible range, the six windows look similar for a steady unit.

Pass: one complete feature table for one trial, with no missing or impossible values. Write this as a script in `codes/` [location to decide]; the data work stays in the usual Excel/R/Python split.

## P5. Fault checks (separate visit, injection unit, technician present)

From the fault plan, before any counted data:

| Check | Pass condition |
|---|---|
| F1, blocked return air | No ice and no leak over the whole fault period; otherwise reduce the covered area |
| F2, lowest fan speed | Unit runs steadily, no ice |
| F3, loose front panel | The panel cannot fall, and the raw vibration signal differs from normal |

Record 2 trials per condition (normal, fault) for each fault. Judge F3 from the raw vibration signal, not from any anomaly score. If F3 shows nothing, decide on a replacement before collection. Fix the severity values ([50 % of filter area], [lowest setting], [which latches, gap in mm]) from what the pilot shows.

## What to record

- Start times, nodes' battery levels, RSSI from `c`, every disturbance, anything the nodes did unexpectedly.
- The time the whole visit takes including mounting and removal (the plan estimates about 80 minutes per fault, about 4 hours per unit for three faults).
- Whether the room air speed measurement takes the planned 9 minutes per phase.

## Open items before the pilot

- Which unit and which room [to choose]; permission to run and change settings in an occupied room.
- Ambient node position and the probes' mounting (A = outlet, B = coil, C = inlet; how each is fixed in place is still to confirm on site).
- Adviser and technician agreement on the faults (needed before P5; P1 to P4 do not need it).
- The airflow decision (failed Table C) does not block the pilot: collect it uncalibrated.

## Done when

P1 to P4 pass on a healthy unit, P5 passes on the injection unit, the warm-up time and severity values are fixed, and the procedure plan's [brackets] are filled. Then data collection starts and the draft's 3.1.10 is updated with the pilot results.
