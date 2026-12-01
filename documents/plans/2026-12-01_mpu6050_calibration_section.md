# Plan: Rewrite the MPU6050 calibration procedure (Section 3.1.10.4)

**Author:** Claude (planner). **Implementer:** Opencode. **Date:** 2026-12-01.
**Status:** Superseded on 2026-12-01. No reference sensor exists, so Section 3.1.10.4 is now an offset correction only. Do not run.

## Goal

Replace the current MPU6050 section (3.1.10.4) in `documents/draft/03_Chapter_3_1_10_Sensor_Calibration_Methods.md` with a **simplified bench calibration** in the same style as Sections 3.1.10.2 (BME280) and 3.1.10.3 (SCT-013): a correction equation per axis and a simple pass/fail. It is not a hypothesis test.

This section is the MPU6050 subsection of 3.1.9 in `Thesis II Proposal Draft.docx`. The researchers paste it there themselves.

## Decisions

- **Accelerometer only.** No gyroscope calibration: the vibration features (RMS, kurtosis, peak frequency) use acceleration only.
- **Two six-position runs.** Run 1 fits offset and scale. Run 2, after repositioning, checks them. This replaces the held-out `−Z` position, which left the Z axis with only one end to fit from.
- Offset and scale come from the `+1 g` / `−1 g` pair of each axis. No regression, R², p-values, confidence intervals, or uncertainty budget.
- No separate scale-error or cross-axis pass/fail. Off-axis readings are dominated by hand placement, so they are reported only.
- No vibration reference or shaker. The section states that frequency response is not validated.
- Range and filter settings are `[TO CONFIRM]`. Do not invent them or read them into the text from firmware.

## Files to change

Only `documents/draft/03_Chapter_3_1_10_Sensor_Calibration_Methods.md`. Do not edit any `.docx`, any `.ino`, or `documents/notes/`.

## Changes

### 1. Replace section 3.1.10.4

Delete everything from `## 3.1.10.4 Validation Procedure for the MPU6050 Accelerometer` up to (not including) `## 3.1.10.5 Validation Procedure for the Airflow Sensor (Conditional)`. Insert the text below, keeping the `---` separator before 3.1.10.5. Keep the section number and **Table 3.14**.

---

## 3.1.10.4 Validation Procedure for the MPU6050 Accelerometer

The purpose of this experiment is to correct the offset and scale of the three accelerometer axes of the MPU6050, and to check its noise level and sampling rate, before the readings are used in the vibration feature group. The gyroscope is not calibrated because no model feature uses it.

### Reference

The reference is gravity. An axis pointing straight up should read `+1 g`, an axis pointing straight down `−1 g`, and a horizontal axis `0 g`. A digital level `[TO CONFIRM: model, or phone level app]` is used to level the test surface.

### Sensor Setup and Preliminary Inspection

The MPU6050 shall be fixed to a rigid rectangular block so that each axis is perpendicular to one face of the block. The block is placed on a level surface that is free from vibration. The accelerometer range `[TO CONFIRM: for example ±2 g]` and the digital low-pass filter setting `[TO CONFIRM: cutoff below 50 Hz]` shall be the same as in data collection. The firmware shall output raw (uncorrected) readings in g at 100 Hz `[TO CONFIRM: logging firmware]`. The sensor shall be powered for at least 5 minutes before logging and checked for detection and plausible readings on all three axes.

### Procedure

**Six positions.** The block is rested on each of its six faces:

`+X up`, `−X up`, `+Y up`, `−Y up`, `+Z up`, `−Z up`

At each position:

- Wait until the block is still, about 10 seconds.
- Record 1,000 samples (10 s at 100 Hz) without touching the block or the table.
- Compute the mean of all three axes.

**Run 1** goes through the six positions and is used to compute the correction. **Run 2** repeats the six positions after the block has been lifted and placed again, with the Run 1 correction applied, and is used to check it.

**Static record.** With the block at `+Z up`, record 60 seconds (6,000 samples) for the noise level and the sampling rate.

### Calibration

For each axis, let $m_{+}$ be the Run 1 mean with that axis pointing up and $m_{-}$ the mean with it pointing down. The offset $b$ (in g) and the scale $S$ are

$$b = \frac{m_{+} + m_{-}}{2}, \qquad S = \frac{m_{+} - m_{-}}{2}$$

and the corrected reading is

$$a_c = \frac{a^{\mathrm{raw}} - b}{S}$$

Report `b` and `S` for each of the three axes.

### Data Processing and Error Analysis

For each Run 2 position, compute the error of the corrected mean on the vertical axis against `+1 g` or `−1 g`:

$$e = \left|\bar{a}_c - a^{\mathrm{ref}}\right|$$

The readings of the two horizontal axes are reported as a check of placement and axis alignment.

The noise level of each axis is the standard deviation of the 60-second static record. The sampling rate is the number of samples divided by the elapsed time of the same record.

### Validation Criteria

| Parameter | Acceptance criterion `[provisional]` |
|---|---|
| Sensor functionality | Sensor is detected and gives plausible readings on all three axes. |
| Accuracy | Corrected error of the vertical axis ≤ 0.02 g at all six Run 2 positions. |
| Noise level | Standard deviation ≤ 0.01 g on each axis. |
| Sampling rate | 100 Hz ± 1 %. |
| Horizontal-axis readings | Reported; not a pass/fail criterion. |

The tolerances are provisional and are fixed before testing.

### Data Recording

| Position | Expected (g) | Run 1 mean (g) | Run 2 corrected mean (g) | Error (g) | Horizontal axes (g) |
|---|---|---|---|---|---|
| +X up | +1 | | | | |
| −X up | −1 | | | | |
| +Y up | +1 | | | | |
| −Y up | −1 | | | | |
| +Z up | +1 | | | | |
| −Z up | −1 | | | | |

| Axis | Offset b (g) | Scale S | Noise level (g) |
|---|---|---|---|
| X | | | |
| Y | | | |
| Z | | | |

*Table 3.14 Format tables for MPU6050 static validation.*

### Interpretation of Results

The accelerometer passes when all criteria above are met. If it fails, the mounting on the block, the level of the surface, the range and filter settings, and the wiring shall be examined and the test repeated. The fitted offsets and scales replace the offset-only biases currently in firmware.

This is a static calibration. It corrects offset and scale but does not check the response of the sensor to vibration at different frequencies, and no vibration reference is used. The vibration features are therefore interpreted as relative indicators for comparing readings from the same node and mounting, not as calibrated vibration measurements.

---

### 2. Update the intro sentence

The sentence

> The BME280 and the SCT-013 follow the simplified field comparisons in Sections 3.1.10.2 and 3.1.10.3; the remaining sensors are being revised to the same simplified approach.

becomes

> The BME280, the SCT-013, and the MPU6050 follow the simplified procedures in Sections 3.1.10.2 to 3.1.10.4; the airflow sensor procedure is being revised separately.

## Out of scope

- Applying the new offsets and scales in firmware, or writing the 100 Hz logging sketch.
- The airflow section (3.1.10.5).
- The "Common protocol", "Uncertainty budget", and "Decision rule" paragraphs of the intro.
- Table renumbering in the main thesis file.

## Done when

- The `.md` has one 3.1.10.4 section with the text above, and no leftover held-out position, regression on `a^true`, cross-axis criterion, scale-error criterion, or uncertainty budget in it.
- The intro sentence is updated; the closing table-numbering note is unchanged.
- All `[TO CONFIRM]` placeholders remain.
- No other file is changed. Report any place where the existing text did not match this plan instead of improvising.
