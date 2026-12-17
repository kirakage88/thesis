# Plan: Airflow sensor validation outcome and how the study handles it (2026-12-11)

**Status:** pending adviser agreement. No new data collection is possible, so this plan works from the one completed run. It overrides the "conditional" airflow wording in the proposal draft until the draft is updated (researchers update the draft themselves; no draft text is written here).

**Source data** (all in `calibration/airflow/calibration_20261211/`): `airflow_calibration_20261211.csv` (raw, 4 levels x 30 readings), `.xlsx` (formulas, Table C check, chart) and `.png` (scatter with fit). Sketch: `codes/calibration/airflow_calibration/airflow_calibration.ino`. Protocol: `documents/draft/03_Chapter_3_1_10_5_Airflow_Sensor_Validation.docx`. Reference instrument: RS PRO 3893 handheld anemometer, read by eye and typed in.

## Result of the run

| Level       | Ref mean (m/s) | Raw mean (m/s)   | Raw / ref | Raw RSD                         | Within tolerance after fit       |
| ----------- | -------------- | ---------------- | --------- | ------------------------------- | -------------------------------- |
| 0 (no flow) | 0              | 0.076 (SD 0.018) | n/a       | n/a | n/a (zero offset, reported only) |
| 1 (speed 1) | 2.51           | 3.94             | 1.57      | 8.4%                            | 17/30                            |
| 2 (speed 3) | 3.05           | 5.30             | 1.74      | 15.1%                           | 11/30                            |
| 3 (speed 5) | 4.01           | 5.50             | 1.37      | 9.3%                            | 10/30                            |

- Pooled fit `V_ref = 1.009 + 0.444 * V_raw`, R^2 = 0.39 (n = 90).
- Table C: functionality PASS; accuracy FAIL (needs >= 95% per level); repeatability FAIL (needs RSD <= 5%). Overall FAIL.
- Within Levels 2 and 3 the sensor/reference correlation is about -0.14 and -0.10. Levels 2 and 3 barely separate on the sensor (5.30 vs 5.50) although the reference differs by about 1 m/s.
- The reference display was unsteady and was read at one instant, paired with a 100 ms sensor snapshot, so the pairs are mismatched in time. This is the most likely cause; it cannot be separated from a sensor fault with this data.
- Dropping Level 3 does not pass (Level 2 stays at 21/30, slope falls to 0.22). It is not an allowed fix.

## Outlier removal (decided 2026-12-11, run in R)

The researchers decided to remove outliers from the calibration data. Workflow (decided 2026-12-11): **data cleaning in Excel, analysis only in R.**

- Cleaning: `calibration/airflow/calibration_20261211/airflow_calibration_20261211_analysis_ready.xlsx`. Sheets: `raw` (the raw CSV), `levels` (per-level median/MAD, cell K2 = k), `cleaning` (formula flags, `keep` column), `analysis_ready` (kept rows as values; the only sheet R reads for the analysis), `README`.
- Analysis: `codes/calibration/airflow_calibration/analyze_airflow_calibration.R` (tidyverse, `lm`, paired Wilcoxon signed-rank, Spearman, ggplot2). Outputs `results.md` and `_plot.png` in the same folder.

- **Rule (set once, per level):** a reading is an outlier if its raw value, or (Levels 1-3) its reference value, is more than 3 scaled MADs from the level median (`|x - median| > 3 * 1.4826 * MAD`). Because readings are rounded and Level 0's MAD is 0, the scaled mean absolute deviation (`1.2533 * mean|x - median|`) is used when MAD = 0.
- **Excluded (4 of 120):** Level 0 reading 12 (raw 0.16); Level 1 reading 21 (ref 2.28); Level 2 readings 1 (raw 4.33) and 2 (raw 1.40).
- **Result, still FAIL:**

| Level | n | Raw RSD | Within tolerance after fit | Accuracy | Repeatability |
|---|---|---|---|---|---|
| 0 | 29 | n/a | zero offset 0.072 m/s, SD 0.006 | n/a | n/a |
| 1 | 29 | 7.74% | 23/29 (79.3%) | FAIL | FAIL |
| 2 | 28 | 4.54% | 10/28 (35.7%) | FAIL | PASS |
| 3 | 30 | 9.32% | 12/30 (40.0%) | FAIL | FAIL |

- Fit without outliers: `V_ref = 0.514 + 0.540 * V_raw`, R^2 = 0.467 (n = 87); slope 95% CI [0.416, 0.665]. With all data it was `1.009 + 0.444 * V_raw`, R^2 = 0.391.
- Within-level Spearman, raw vs. reference: Level 1 rho = 0.49 (p = 0.008); Level 2 rho = -0.17 (p = 0.38); Level 3 rho = -0.13 (p = 0.49). Only Level 1 shows an association.
- Paired Wilcoxon signed-rank, sensor vs. reference (Holm across 3 levels): all three levels p about 5.5e-06, with the sensor reading 1.5-2.4 m/s above the reference (median difference). This is a systematic bias, not noise.
- The removed points are also flagged in the `cleaning` sheet, and the all-data numbers above stay as the first result. Report both in Chapter 4, with the rule stated. Removing outliers changes the numbers but not the verdict, so decisions 1-6 below are unchanged. The fitted constants are still not used (decision 2).

## Where it goes in the draft

The validation results (Table 3.15 data, the fit, the Table C verdict, the plot) are reported in Chapter 4, not Chapter 3. Section 3.1.10.5 keeps only the procedure and criteria. The researchers write the Chapter 4 text; the files above are the source for it.

## Decisions

1. **Report the validation as FAIL**, with the zero offset, the level means and the likely cause above. Do not loosen the Table C criteria, drop a level, or change the fit after seeing the data.
2. **Do not use the fitted constants.** The airflow node firmware (not yet written) uses the raw value `V_raw = 12 * pin_V` with no correction (equivalent to `a = 0, b = 1`).
3. **Keep the two airflow features (mean, std per window) as an uncalibrated relative signal.** The scaler, PCA and models are fitted on healthy training windows only, so a constant offset or scale in the airflow channel has no effect. What matters is a stable zero, a response to flow and a steady reading at the 3 m louver position. The first two are supported by this run; the third is not tested.
4. **Add a sensitivity analysis, no new data:** run the H1/H2 pipeline with the airflow features (20 features) and without them (18 features), and report whether the conclusions change. For H3 the existing counts apply: 17 features with airflow vs. 15 without.
5. **H3 is unaffected** at the PMV step: it uses the separately measured room air speed, not this sensor.
6. **Adviser question:** whether the airflow features stay in the main design (recommended, with item 4 as backing) or the 18-feature design becomes the main one. This also settles the open question of what happens to H3 when airflow validation fails.

## Optional, only if time allows

One 5-minute side-by-side check at a single fan speed: average the sensor over 30 s and note the reference every 5 s for 30 s, then compare the two averages. This would show whether the reference was the problem. Not required for any decision above.

## Constraints

- `documents/notes/` and the proposal draft are written by the researchers only.
- Do not change firmware constants other than as stated in decision 2, and only when that firmware is written.
- Per `AGENTS.md`, no pressure/voltage/power features anywhere.

## Done when

- The researchers have the result and decisions above and the adviser has answered the question in decision 6.
- The analysis pipeline, when written, takes a flag to include or exclude the two airflow features and reports both runs.
- The airflow node firmware, when written, uses the raw value and no fitted constants.
