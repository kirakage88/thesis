# Plan: Airflow sensor calibration and validation firmware (2026-12-09)

**File:** `codes/calibration/airflow_calibration/airflow_calibration.ino`

**Source procedure:** `documents/draft/03_Chapter_3_1_10_5_Airflow_Sensor_Validation.docx` ("3.1.10.5 Validation Procedure for the ZTS-3000-FSJT-V05 Airflow Sensor").

## Hardware & Constants

- Board: ESP32-C3 Super Mini (`Tools > USB CDC On Boot > Enabled`, Serial 115200, Newline ending).
- Wiring: `experiment/airflow_node_schematic.svg` — ZTS-3000-FSJT-V05 on 12 V DC supply; signal through two 10 kΩ resistors to `SIGNAL_PIN = 3` (ADC1); common ground.
- ADC settings: 12-bit resolution, `ADC_11db` attenuation, read via `analogReadMilliVolts(SIGNAL_PIN)`.
- Sampling: 20 reads spaced 5 ms apart (100 ms / 10 Hz window) per sample, identical to `airflow_check.ino` and `airflow_live.ino`.
- Raw conversion: `sensor_V = 2.0 * pin_V`, `V_raw = 6.0 * sensor_V = 12.0 * pin_V`.
- Starting wind speed threshold: `0.30 m/s`; over-voltage warning threshold: `pin_V > 2.6 V`.

## Protocol & Serial Commands

Four levels in one session (`N_LEVELS = 4`, `N_PAIRS = 30` readings per level, spaced 10–15 s apart):
- **Level 0:** No flow (fan OFF, `0 m/s`) — measures zero offset mean and SD.
- **Level 1:** JisuLife Handheld Fan 7 Speed 1.
- **Level 2:** JisuLife Handheld Fan 7 Speed 3.
- **Level 3:** JisuLife Handheld Fan 7 Speed 5.

Commands:
- `<number>` (e.g. `1.45` or `0`): samples one 100 ms (20-read) raw reading immediately, pairs it with the entered reference anemometer value (in m/s), stores the pair at the current level, and prints the CSV row (`level,reading,pin_V,sensor_V,ref_m_s,raw_m_s,raw_abs_err_m_s`).
- `z`: records all 30 no-flow readings at Level 0 automatically spaced 10 s apart (`ref_m_s = 0.00`; send `a` to abort early).
- `level <0..3>`: jumps to or restarts a specific level.
- `u`: undoes the last recorded reading in the current level.
- `s`: prints current progress across all 4 levels.
- `c`: fits the linear regression `V_ref = a + b * V_raw` across all paired readings from Levels 1–3, prints Table 3.15 (all paired rows with corrected values and absolute errors, plus Mean/SD for Level 0 and Mean/MAE for Levels 1–3), evaluates the Table C acceptance criteria, and outputs paste-ready `AIRFLOW_A` and `AIRFLOW_B` constants.
- `reset`: clears all stored readings in RAM.

## Validation Criteria (Table C)

1. **Sensor functionality:** Plausible zero reading in still air, and raw mean rises strictly with airspeed across Levels 1, 2, and 3 (`mean_1 < mean_2 < mean_3`, all above the `0.3 m/s` starting wind speed).
2. **Accuracy:** Corrected error `|V_c - V_ref| <= max(0.10 * V_ref, 0.20)` for at least 95% of readings (`>= 29/30`) at each flow level (Levels 1, 2, and 3).
3. **Repeatability:** Relative standard deviation `SD(V_raw) / Mean(V_raw) <= 5%` at each flow level (Levels 1, 2, and 3).
4. **Zero offset:** Reported (mean and SD at Level 0); not a pass/fail criterion.

## Revision after review (2026-12-09)

- `u` undoes the most recent reading across levels (`lastRecordedLevel`), switching back to that level after an auto-advance.
- Reference values <= 0 are rejected at Levels 1-3.
- `z` advances to the next incomplete level (not always Level 1) and refuses to overwrite existing Level 0 data unless sent as `z force`.
- Abort during `z` drains the serial buffer; any `a`/`A` aborts.
