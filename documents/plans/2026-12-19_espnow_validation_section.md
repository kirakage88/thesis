# Plan: ESP-NOW tests in Chapter 3 (validation) and Chapter 4 (2026-12-19)

Paper workflow step 1 (plan). Step 2 (writing it into the local `Thesis II Proposal Draft.docx` with yellow highlights, after saving a copy as `documents/Thesis II Proposal Draft (before ESP-NOW edit).docx`) is not done yet; re-read the local draft first, because the researcher replaces it from SharePoint.

Sources: `calibration/espnow/` (README, T1 to T5, `SKETCHES.md`, results in `results_20261216/` and `real_data_tests/`), `documents/plans/2026-12-16_espnow_tests.md`, `documents/plans/2026-12-17_current_node_wifi_supabase_fallback.md`, `documents/plans/2026-12-17_logger_and_t4a_setup.md`, the four node plans of 2026-12-18.

## Where it goes

- **Chapter 3, 3.1.9 VALIDITY EXPERIMENTS.** The draft has headings 3.1.9.1 (DS18B20) and 3.1.9.2 (BME280); the current, accelerometer and airflow procedures follow in the same section. Add one new subsection at the end, **3.1.9.6 VALIDATION PROCEDURE FOR THE WIRELESS LINK AND DATA COLLECTION** (confirm the number against the final SharePoint draft; the old file name `03_Chapter_3_1_10_5_Airflow_Sensor_Validation.docx` shows the airflow text may also be numbered 3.1.10.5).
- **Chapter 4, 4.1 SENSORS VALIDITY EXPERIMENT.** Add one subsection after the calibration results (next free number, for example 4.1.6): **Wireless link and data collection validation**. Chapter 4 currently has only 4.1.1 (BME280) and 4.1.2 (DS18B20); the other results are still to be written (roadmap step "Report the calibration results").
- Do not touch 3.1.4 (hardware) or 3.1.10 (experimental procedure) beyond a one-line cross reference.

## Chapter 3 text (3.1.9.6): what to write

1. **Purpose.** Show that the three ESP-NOW nodes (ambient, vibration, airflow) and the Wi-Fi current node deliver every sample of a 60-s trial to the laptop, and that rates of 100 Hz, 10 Hz and about 1 Hz can be placed on one 100 ms time base.
2. **Setup.** Receiver R on USB to the laptop; nodes in station mode on channel 1, long-range mode, TX power 8.5 dBm, power save off. Each trial: the logger broadcasts START (trial id and time), each node answers with an acknowledgement, collects 600 steps of 100 ms (vibration 6,000 at 100 Hz), sends numbered packets (batches of 10 or 25 samples, 13-byte header plus payload, 250 bytes at most), and resends until the receiver acknowledges. Samples are placed by packet number, not arrival time. The current node uploads rows of 10 samples to Supabase over Wi-Fi all the time (no START); the logger fetches its rows for the trial's UTC window after the trial and measures the laptop's offset from internet time.
3. **Tests and pass rules** (state them as a table, one row per test; the numbers are the proposed limits in the T files):
   - T1 board check: 0 missing in both directions, round trip well under 50 ms, mean RSSI of each board within about 6 dB of the others.
   - T2 load and packet size: 0 missing at the planned traffic for 10 min; under 0.1 % at double rate; 250-byte packets arrive.
   - T3 range and placement: RSSI better than about -80 dBm and 0 missing at each real position; a 20 m or more check with walls. Do not open the live electrical panel.
   - T4 different rates into one line: every normal trial complete (counts 600 / 6,000 / 600 / 600 samples, 0 missing, 0 wrong values, 600 lines built), START spread under 50 ms, and a dropout trial must be reported INCOMPLETE.
   - T5 failure behaviour (the 10-minute run was dropped 2026-12-19): reboot, receiver unplug, out of range and ABORT behave as expected.
4. **Current node path.** Why it is not ESP-NOW (its link at the electrical panel was weak in T3 and failed the long run), the Wi-Fi/Supabase path, the buffer (10 min), and the rule that late rows are fetched for up to 90 s after a trial.
5. **Completeness rule.** A trial counts only if every node returned every sample and no sensor reported invalid values (logger rules: more than 10 % invalid readings, a probe with none, a frozen accelerometer, or an out-of-range airflow reading makes the trial INCOMPLETE). An incomplete trial is repeated.
6. **Data recording tables.** One table per test in the style of Tables 3.15 to 3.19: for T1 board, MAC, sent, received, missing, RSSI; for T3 position, wall, RSSI mean and min, missing; for T4 trial, samples per node, missing, duplicates, START spread.
7. **Limitations.** Manual events cannot show alignment better than about 0.5 s and the airflow output steps about every 2 s, so the 50 ms target is not tested by an event; alignment rests on the START spread (nodes 1, 3, 4) and the measured internet-time offset (current node). Clock drift is covered by the crystal tolerance (about 50 ppm, 3 ms in 60 s) unless the 10-minute drift run is done.

## Chapter 4 text: what to report

- **T1 to T3:** one table each from `calibration/espnow/results_20261216/` (per-board RSSI and loss; T2 loss at 0.5 to 1 m, no packet dropped by R in any run; T3 RSSI per position). State the T3 outcome that decided the design: the current node (board 2) failed the 10-minute run through the wall, which led to the Wi-Fi/Supabase path (resend on board 2 gave 0 missing over 5 min).
- **T4 (2026-12-18/19):** fake-data trials (3 of 4 complete; the incomplete one had no node answer START and is reported); each real sensor alone; the three ESP-NOW sensors together at close range and at 5 m (4 trials, all complete); the field positions (4 complete trials: 60 / 240 / 60 packets and 600 current samples, 0 missing, 0 duplicates, START spread 7.5 to 10.4 ms, RSSI -79 to -93 dBm for the ESP-NOW nodes); the dropout trial (airflow node unplugged: INCOMPLETE, `missing [4]`).
- **Sensor response in the field:** each sensor responded within one 100 ms sample of its own event (tap about 4,000 counts against 40 at rest; load 2.4 to 7.2 A in one window; puff 0.16 to 1.8 m/s in one sample, then a 2-s step).
- **Not measured:** event alignment, clock drift, T5. Say so in the text.

## Figures and tables to prepare

- Block diagram of the data path (nodes to receiver to laptop; current node to Supabase to laptop). This is the same figure as the roadmap step "Add the system architecture diagram"; reuse it, do not draw a second one.
- RSSI-by-position table (T3) and the trial completeness table (T4).
- Optional: one plot of a trial's 100 ms line (`line.csv`) showing the three sensors on one time axis.

## To confirm with the researchers / adviser

- Subsection numbers (3.1.9.6, Chapter 4 number).
- The proposed limits (50 ms alignment, 6 dB between boards, -80 dBm, under 0.1 % at double rate).
- Whether to report T5 before submission or list it as future work.
- That the current node's Wi-Fi path is stated as a design change made after T3, not hidden.
- The raw field RSSI of -79 to -93 dBm is below the -80 dBm rule for some nodes even though no packet was lost: either relax the rule to "0 missing with long-range mode" or report it as a deviation.

## Done when

The local draft has the 3.1.9.6 text and the Chapter 4 subsection, highlighted yellow; every number traces to a file under `calibration/espnow/`; the researcher has copied it to SharePoint.
