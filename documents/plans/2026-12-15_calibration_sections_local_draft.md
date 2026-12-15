# Plan: Write the calibration procedures and results into the local draft (2026-12-15)

**Status:** ready to implement when asked. Follows the paper workflow decided 2026-12-15 (see `AGENTS.md`): plan → local draft with highlights → SharePoint draft (final, by the researcher). The roadmap has one step per sensor in Stage 3 ("Write the … into the local draft"); this plan is the single source for all five.

## Rules for every sensor

1. Re-read the local `Thesis II Proposal Draft.docx` first. The researcher may have saved a newer SharePoint copy over it; if so, the draft wins over this plan wherever they differ.
2. Save a backup before editing: `documents/Thesis II Proposal Draft (before <section> edit).docx`.
3. Mark every added or changed passage with a yellow highlight, as sections 3.1.9.1 and 3.1.9.2 already do. Leave unchanged text unhighlighted.
4. Procedures go in Chapter 3 (3.1.9). Results (tables, equations, plots, verdicts) go in Chapter 4, per `documents/plans/2026-12-11_airflow_validation_outcome.md`. Section 3.1.9 keeps the procedure and criteria only.
5. Do not loosen a pass limit after seeing data. Where a limit was changed after the data (BME280 range), report it as a deviation.
6. Fitted constants are **not** in firmware yet for any sensor. The draft must not say they are. Keep all corrections in one file, applied in firmware or in the pipeline, never both (roadmap step "Apply the corrections").
7. Statistics are run in R (decided 2026-12-11). Quote numbers from the R outputs, not from the sketches.
8. Do not write into `documents/notes/`.
9. When done, tell the researcher which sections are highlighted so they can copy them to SharePoint (roadmap step "Copy the DS18B20 and BME280 updates to the original draft", which should be widened to all five).

## Current state of the local draft (read 2026-12-15, file saved 2026-12-14)

| Section | State |
|---|---|
| 3.1.9.1 DS18B20 | Rewritten and highlighted. Needs the fixes in S1 below. |
| 3.1.9.2 BME280 | Rewritten and highlighted. Needs the fixes in S2 below. |
| SCT-013 | Old text: plug-in power meter, lamps and heater loads, ±5 % limit. Rewrite (S3). |
| Airflow | Old text: "conditional", "withheld level", 3 levels. Rewrite (S4). |
| MPU6050 offset | Old text: MPU6050, "ACCELOREMETER", `-g` expected values, no filter or range value. Update (S5). |
| Chapter 4 | Old results; Probe B (1.844, 0.968) does not match the firmware. Replace (S6). |

The SCT-013, airflow, and MPU6050 headings are not numbered in the draft (they run on after 3.1.9.2). Number them 3.1.9.3 to 3.1.9.5 only if the researcher agrees; the roadmap currently cites them as "3.1.9".

---

## S1. DS18B20 (3.1.9.1)

**Source data:** `calibration/ds18b20/calibration_20261214/` (level CSVs, `ds18b20_calibration_20261214_analysis_ready.xlsx`, `ds18b20_equations_20261214.csv`, `ds18b20_level_results_20261214.csv`, plot). Sketch `codes/calibration/ds18b20_calibration/`, R script `analyze_ds18b20_calibration.R`. Plan `2026-12-14_ds18b20_calibration.md`.

**Procedure changes (Chapter 3):**
- Hot level: the draft says "about 50 °C"; the run used about 60 to 64 °C (mean reference 61.6 °C). Change it, or say the level is "a hot water bath of 60 °C or more".
- State the ice-bath reference mean was 1.3 °C, not 0 °C (see caveat).
- Keep the criteria: ±1.0 °C for ≥ 95 % of readings per level, SD of probe − reference ≤ 0.2 °C.
- Confirm the RS52 accuracy (±1 °C is the listed figure, not confirmed from the manual).

**Results (Chapter 4):**

| Probe | a | b | R² |
|---|---|---|---|
| A | 1.8027 | 0.9773 | 0.99997 |
| B | 1.8654 | 0.9864 | 0.99999 |
| C | 1.9333 | 0.9697 | 0.99999 |

Every probe passes at every level: 100 % of readings within ±1.0 °C, corrected MAE 0.05 to 0.17 °C, SD of difference ≤ 0.084 °C. Raw MAE was 0.06 to 1.92 °C. Level means (reference): 1.28, 28.43, 61.64 °C. Report slope p-values from `ds18b20_equations_20261214.csv` (about 1e-199 to 1e-223).

**Caveats to state:**
- The RS52 read 1.2 to 1.4 °C in the ice bath while the probes read −0.4 to −0.7 °C. The reference may be biased low-end; check the RS52 at 0 °C before the constants go into firmware. If it reads high there, the fits shift.
- Level 2 reading 20 was a typing error (28.00 → 28.40); the original is kept in the raw file.
- Because no level is withheld, corrected errors are a check, not an independent validation (already in the draft).

## S2. BME280 (3.1.9.2)

**Source data:** `calibration/bme280/calibration_20261215_classroom/` (the accepted run). The earlier run in `calibration_20261215/` is omitted from the draft and Chapter 4; do not report it. Sketch `codes/calibration/bme280_calibration/`. Plan `2026-12-14_bme280_calibration.md`.

**Procedure changes (Chapter 3):**
- Minimum temperature range between lowest and highest level: lower from about 8 °C to at least 5 °C (the levels span 7.3 °C). Give the reason: L2 (the open-air canteen) is the hottest place we can reach, and L1 (the conditioned room) is about the lowest room temperature, lower only near an air conditioner. This was changed after the data were seen, so call it a deviation and confirm it with the adviser.
- The levels were recorded on two days (2026-12-14 and 15), not one session.
- Levels used: L1 conditioned room 25.8 °C, 38 %RH; L2 open-air canteen, 10:30, more than 40 people, 33.1 °C, 62 %RH; L3 classroom, midday, 30.5 °C, 70 %RH. The draft lists the canteen as the third level; reorder to match.
- Fill in the thermo-hygrometer make and model and confirm its ±0.1 °C / ±1 %RH accuracy against its document.

**Results (Chapter 4):** temperature `ref = 1.3429 + 0.9564 × raw` (R² 0.9975); humidity `ref = 5.3902 + 1.0637 × raw` (R² 0.9957). All levels pass: temperature within ±0.5 °C for 96.7 to 100 %, humidity within ±3 %RH for 100 %. Raw mean error: −0.19, +0.16, −0.10 °C and −7.2, −9.4, −8.8 %RH. Humidity raw bias is large and consistent, so the correction is worth keeping.

**Caveats:** check L2 reading 25 (reference recorded as 32.30 between readings of 33.30; passes either way). The draft's "slope-only" warning stays.

## S3. SCT-013 current sensor

**Source data:** `calibration/sct013/calibration_20261215/` (accepted run), `calibration_20261214/` (20-turn run, kept, not used for the fit). Sketch `codes/calibration/sct013_calibration/`, R script `analyze_sct013_calibration.R`. Plan `2026-12-14_sct013_calibration_firmware.md`.

**Procedure changes (Chapter 3), rewrite the section to what was run:**
- Reference: Lutron CM-6156 clamp meter (the only meter available), not a power meter. Its error is about ±1.5 A, so the load wire is looped through its jaws 10 times (`t <n>`; the first run used 20) and the typed reading is divided by the turns. Remove the power-meter, voltage and `I = P / V` text.
- Levels: no load plus three loads: HODEKT HDK 102 (800 W, about 4.0 A), Hanabishi HI-87 (1,000 W, 4.6 A), Hanabishi HWK-517 XWHT (1,500 W, 6.6 A), 30 readings each. A 300 W heat gun made the ADC clip and was dropped.
- Pass rules (replace ±5 % / ±0.1 A): within ±10 % of the reference for ≥ 95 % of readings per level; SD ≤ 2 % at a fixed level. Keep the 30-minute drift check (`d` command) and report the noise floor, not as pass/fail.
- Note the coil test lead is mains wiring built by a technician; keep the safety paragraph.
- Fill the remaining TO CONFIRM items (ADC pin, unit current range from nameplates; inverter splits about 2.6 to 7.6 A).

**Results (Chapter 4):** `ref = −0.208 + 0.9892 × raw`, R² 0.9987, slope 95 % CI [0.9815, 0.9969]. All three levels pass: 100 % within ±10 %, largest corrected error 3.2 %, raw SD 0.46 to 1.33 %. Raw reading was 4.2 to 6.2 % high. No-load noise floor: mean 0.55 A, SD 0.18 A, floor 1.1 A (mean + 3 SD), so loads below about 1.1 A cannot be measured.

**Caveats to state:**
- The levels span only 4.0 to 6.6 A; units draw up to about 7.6 A and as low as 2.6 A.
- The clamp meter's own error (about 4 to 5 % at these currents) is as large as the errors being checked.
- The 2026-12-14 run read 13 % high at 6.4 A against 4 % on 2026-12-15; not explained. Its low load also failed repeatability (3.8 % against 2 %).
- Suggested redo (not required for the draft): add levels near 2.5 A and 9 to 10 A, and repeat a level near 6 A.
- The "real unit check" in the draft stays as written.

## S4. Airflow sensor (ZTS-3000-FSJT-V05)

**Source data:** `calibration/airflow/calibration_20261211/` (raw CSV, analysis-ready .xlsx, `_results.md`, plot), `calibration/airflow/checks/` (2026-12-09 bring-up). R script `codes/calibration/airflow_calibration/analyze_airflow_calibration.R`. Protocol text `documents/draft/03_Chapter_3_1_10_5_Airflow_Sensor_Validation.docx`. Outcome plan `2026-12-11_airflow_validation_outcome.md`.

**Procedure changes (Chapter 3):**
- Remove "conditional", "executed only if validated", "withheld level" and "polynomial where nonlinear" wording. The sensor is always implemented; the airflow features stay in the design as an uncalibrated relative signal unless the adviser decides otherwise.
- Protocol run: four levels (Level 0 no flow, then three fan speeds) × 30 pairs, `V_ref = a + b × V_raw`, Table 3.15 output and Table C pass/fail (accuracy ≥ 95 % per level, repeatability RSD ≤ 5 %). Reference: RS PRO 3893 handheld anemometer, read by eye and typed in.
- State the outlier rule: a reading is removed if its raw value or (Levels 1 to 3) its reference value is more than 3 scaled MADs from the level median (`|x − median| > 3 × 1.4826 × MAD`; scaled mean absolute deviation if MAD = 0). Cleaning in Excel, analysis in R.
- Sensor spec (roadmap step "Correct the airflow sensor specifications"): starting wind speed 0.4 to 0.8 m/s, accuracy ±3 % of reading, 0 to 30 m/s, 0 to 5 V; every fan setting in the test must give more than 0.8 m/s. The 2026-12-11 levels (2.5 to 4.0 m/s) satisfy this.

**Results (Chapter 4), report as FAIL and report both the all-data and cleaned versions:**
- Cleaned (4 of 120 removed; Level 0 reading 12, Level 1 reading 21, Level 2 readings 1 and 2): fit `V_ref = 0.514 + 0.540 × V_raw`, R² 0.467 (n = 87), slope CI [0.416, 0.665]. All data: `1.009 + 0.444 × V_raw`, R² 0.391 (n = 90).
- Table C: functionality pass; accuracy FAIL (within tolerance 79.3 %, 35.7 %, 40.0 % at Levels 1 to 3); repeatability RSD 7.74 %, 4.54 %, 9.32 % (only Level 2 passes).
- Zero offset 0.072 m/s (SD 0.006). The sensor reads 1.5 to 2.4 m/s above the reference (paired Wilcoxon, Holm p ≈ 5.5e-6 at all three levels). Spearman raw vs. reference: Level 1 ρ = 0.49 (p = 0.008), Levels 2 and 3 not significant.
- Likely cause (not separable from a sensor fault with this data): unsteady reference display read at one instant, paired with a 100 ms sensor snapshot.

**Decisions to carry into the text (all pending adviser agreement):** report FAIL without loosening Table C or dropping a level; the fitted constants are not used (firmware uses `V_raw = 12 × pin_V`); keep the airflow features with a sensitivity analysis (20 vs. 18 features); H3 is unaffected because it uses the separately measured room air speed. The adviser question (airflow features in or out of the main design) stays open.

## S5. Accelerometer offset correction (MPU6500)

**Source data:** `calibration/mpu6050/mpu6050_offset_before_20261209.csv`, `..._before_summary_20261209.csv`, `..._after_20261209.csv`, `..._check_20261209.csv`. Sketches `codes/calibration/mpu6050_check/`, `mpu6050_offset/`, `mpu6050_corrected/`. Plans `2026-12-07_mpu6050_offset_firmware.md`, `2026-12-08_mpu6500_filter.md`, `2026-12-09_mpu6050_orientation_revision.md`.

**Procedure changes (Chapter 3):**
- The chip is an MPU6500 (`WHO_AM_I` 0x70), not an MPU6050; say so once and keep "MPU6050" only where the draft names the module. It needs the patched Adafruit_MPU6050 copy.
- Settings (identical in check, offset, and data-collection firmware): range ±4 g; accelerometer low-pass about 41 Hz via `ACCEL_CONFIG2` (0x1D) = 0x03, replacing "44 Hz" and "21 Hz" wherever they appear.
- Axes: +X up, +Z outward from the right side of the unit, +Y toward the front. The chip's X and Y read negative as mounted, so firmware multiplies them by −1.
- Expected value: corrected X, Y and Z are all 0 at rest (the X offset includes gravity, about +9.65 m/s² measured). Fix the garbled "−g" / "±g" expected-value text.
- Procedure: 5-minute warm-up, 200 samples at 100 Hz, offset = mean of each axis, then a second 200 samples as a check. Offset correction only (no scale or frequency validation).
- Fix the heading typo "ACCELOREMETER" and "where applied" → "were applied".

**Results (Chapter 4), Table 3.19 format:**

| Axis | Expected | Mean before (m/s²) | SD | Offset | Mean after |
|---|---|---|---|---|---|
| X | 0 | 9.6477 | 0.014 | 9.6477 | 0.00025 |
| Y | 0 | 0.0786 | 0.015 | 0.0786 | 0.00014 |
| Z | 0 | 0.0439 | 0.027 | 0.0439 | −0.00007 |

The old biases in the "Hardcoded calibration" section (`AX_BIAS` etc., from 2026-07-13) are superseded.

**Limitation (keep):** the offsets apply only to the orientation measured; the per-window mean is removed before the vibration features are computed.

## S6. Chapter 4 and appendices (roadmap step "Report the calibration results")

- Replace the old results with one table per sensor from S1 to S5, with the equation, R², per-level pass/fail, and the caveats.
- Show every probe (A, B, C). Fix the Probe B mismatch: Chapter 4's old Probe B (1.844, 0.968) does not match the firmware (1.637, 0.978); both are superseded by 1.8654 + 0.9864 × raw once the RS52 check is done.
- Include the plots: `calibration/ds18b20/calibration_20261214/ds18b20_calibration_20261214.png`, `calibration/bme280/calibration_20261215_classroom/bme280_calibration_20261215.png`, `calibration/sct013/calibration_20261215/sct013_calibration_20261215.png`, `calibration/airflow/calibration_20261211/airflow_calibration_20261211_plot.png`.
- Check section numbers, table numbers (the airflow validation table and the SCT-013 table are both numbered 3.17 in the current draft) and appendix tables.

## Order of work

1. S1 and S2 (smallest changes; already highlighted sections).
2. S3 (largest rewrite).
3. S4 (rewrite plus the outcome decisions).
4. S5.
5. S6 once the others are in.

Each sensor can be a separate session: they touch separate sections, but all edit the same `.docx`, so run them one at a time, each with its own backup.

## Open items for the researchers

- RS52 reading at 0 °C (decides whether the DS18B20 constants stand).
- Thermo-hygrometer make, model and stated accuracy; RS52 manual accuracy.
- Adviser: the 5 °C BME280 range deviation, and whether airflow features stay in the main design.
- Whether to repeat the SCT-013 run over a wider current range.
- Whether to number the SCT-013, airflow and MPU sections 3.1.9.3 to 3.1.9.5.

## Done means

- All five sections and Chapter 4 carry highlighted text matching this plan, with a backup of the draft for each.
- No pass limit changed after the data except the BME280 range, which is flagged as a deviation.
- No text claims the constants are in firmware.
- The researcher has the list of highlighted sections for the SharePoint copy.
