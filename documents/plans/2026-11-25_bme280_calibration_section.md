# Plan: Rewrite the BME280 calibration procedure (Section 3.1.10.2)

**Author:** Claude (planner). **Implementer:** Opencode. **Date:** 2026-11-25.
**Status:** ready to implement.

## Goal

Replace the two long BME280 sections (3.1.10.2 temperature, 3.1.10.3 humidity) in `documents/draft/03_Chapter_3_1_10_Sensor_Calibration_Methods.md` with **one simplified field-comparison procedure** for both BME280 channels. The calibration only needs a correction equation, with R² reported where useful, and a simple pass/fail. It is not a hypothesis test.

## Decisions already made (do not change)

- Reference instrument: an indoor thermo-hygrometer. The HTC-1 (0.1 °C and 1 %RH display resolution) is the current stand-in. **A better reference is assumed to be found later**, so write the section against "the reference thermo-hygrometer" and keep the model name and its accuracy as placeholders, marked `[TO CONFIRM]`.
- Method: sensor and reference side by side, **3 levels** in one session: conditioned room, classroom, open-air canteen (one wall). No chamber, no salt solutions, no withheld validation level.
- 30 paired readings per level, spaced 10-15 s apart, after settling.
- Fit `reference = a + b x raw` per channel, per node, using all three levels.
- Applies to **each thermal node's BME280 separately** (2 nodes). Both nodes are placed beside the same reference at the same time.
- No p-values, confidence intervals, uncertainty budgets, hysteresis tests, or statistical decision rules in this section.

## Files to change

Only `documents/draft/03_Chapter_3_1_10_Sensor_Calibration_Methods.md`. Do **not** edit the `.docx` (the researchers will regenerate it) and do **not** touch `documents/notes/`.

## Changes

### 1. Replace sections 3.1.10.2 and 3.1.10.3

Delete everything from `## 3.1.10.2 Validation Procedure for the BME280 Temperature Sensor` up to (not including) `## 3.1.10.4 Validation Procedure for the SCT-013 Current Sensor`. Insert the section below in its place.

Renumber the later sections and tables so there is no gap: SCT-013 becomes 3.1.10.3 (Table 3.13), MPU6050 becomes 3.1.10.4 (Table 3.14), airflow becomes 3.1.10.5 (Table 3.15). Update the closing note at the end of the file (currently "Tables 3.12-3.16") to "Tables 3.12-3.15". Check the intro (scope table, any "3.1.10.x" cross-references) for stale numbers.

**Replacement text** (keep the existing thesis style, `shall`, and `$$` equations):

---

## 3.1.10.2 Validation Procedure for the BME280 Temperature and Humidity Sensor

The purpose of this experiment is to check the BME280 temperature and relative-humidity channels against a reference thermo-hygrometer and to derive a linear correction for each channel before the readings are used in the ambient feature group. The test is done on each **fully assembled thermal node**, so that the self-heating of the ESP32-C3 is part of the comparison. Both nodes are tested, and each gets its own correction equations.

### Reference Instrument

The reference is an indoor thermo-hygrometer `[TO CONFIRM: model]`. Its stated accuracy is `[TO CONFIRM: ±__ °C, ±__ %RH]`, taken from the manufacturer's specification or calibration certificate. The reference should be clearly more accurate than the BME280 tolerance below (ideally at least three times); if it is not, the tolerance is widened to match and the section states so. The HTC-1 (0.1 °C and 1 %RH resolution) is used until a better reference is found.

### Sensor Setup and Preliminary Inspection

The BME280 shall run at its project configuration (I²C address `0x76`, 10 Hz output) with the deployment firmware, so that self-heating matches field use. The node shall be powered for at least 10 minutes before logging. The sensor shall be checked for detection and plausible readings before the run.

### Procedure

**Levels.** Three locations are used in one session on the same day:

1. a conditioned (air-conditioned) room,
2. a classroom, and
3. an open-air canteen with one wall.

The locations should differ by at least about 5 °C and 15 %RH between the lowest and highest level. If they do not, the session shall be repeated at another time of day or on another day.

At each location:

- Place both thermal nodes and the reference side by side at the same height, shielded from direct sunlight, rain, and direct airflow.
- Wait 15 to 30 minutes after arriving so the nodes and the reference settle. Do not count readings taken during this period. Humidity settles more slowly than temperature.
- Record 30 paired readings (BME280 and reference), spaced 10 to 15 seconds apart. Read the reference at the moment the node prints its value.
- Note unusual conditions such as gusts, sun on the sensors, or rain.

In the open-air canteen, choose a calm, overcast period if possible, because changing air makes the two sensors respond at different speeds and adds error unrelated to calibration.

### Data Processing and Error Analysis

For each level and each channel, compute the mean error and the mean absolute error (MAE):

$$\mathrm{MAE} = \frac{1}{n}\sum_{i=1}^{n}\left|x_i - x_i^{\mathrm{ref}}\right|$$

where $x$ is the BME280 reading (temperature in °C or relative humidity in %RH) and $x^{\mathrm{ref}}$ is the paired reference reading.

### Calibration

For each channel, regress the reference reading on the raw BME280 reading using all paired readings from the three levels:

$$x^{\mathrm{ref}} = a + b\,x^{\mathrm{raw}}$$

The corrected reading is

$$x_c = a + b\,x^{\mathrm{raw}}$$

Report `a`, `b`, and `R²` for each channel and each node. The correction is valid only within the range covered by the three levels and shall not be applied outside it. Because only three levels are used and no level is withheld, the corrected errors at each level are reported as a check but are not an independent validation.

### Validation Criteria

| Parameter | Acceptance criterion `[provisional]` |
|---|---|
| Sensor functionality | Sensor is detected and gives valid temperature and humidity readings. |
| Temperature accuracy | Corrected error within ±0.5 °C for at least 95% of readings at each level. |
| Humidity accuracy | Corrected error within ±3 %RH for at least 95% of readings at each level. |

The tolerances are provisional and are confirmed once the reference accuracy is known. If the raw BME280 already agrees with the reference within the reference's own accuracy, the correction may be left out and the raw reading kept; the result is then reported as agreement, not as a correction.

### Data Recording

| Level | Reading | Reference | Raw | Absolute Error |
|---|---|---|---|---|
| Conditioned room | 1 | | | |
| | … | | | |
| | 30 | | | |
| | Mean / MAE | | | |
| Classroom | 1 | | | |
| | … | | | |
| | 30 | | | |
| | Mean / MAE | | | |
| Open-air canteen | 1 | | | |
| | … | | | |
| | 30 | | | |
| | Mean / MAE | | | |

*Table 3.12 Format table for BME280 temperature and humidity validation (one table per channel per node).*

### Interpretation of Results

A BME280 channel passes when the corrected readings meet the tolerance at all three levels. If it fails, the placement, sun exposure, settling time, and reference placement shall be examined and the session repeated. A slope-only correction (`x_c = b × x_raw`) shall not be used for temperature in °C, because the Celsius origin is arbitrary; an intercept is required. The fitted equations replace the slope-only factors currently in firmware.

---

### 2. Align the common protocol (minimal edit only)

In the intro "Common protocol" and "Decision rule" paragraphs (currently lines ~17-31), add one sentence after the decision rule paragraph:

> The BME280 follows the simplified three-level field comparison in Section 3.1.10.2; the remaining sensors are being revised to the same simplified approach.

Do **not** otherwise edit the intro, the SCT-013 / MPU6050 / airflow sections, or their statistics in this task. Those get their own review passes.

## Out of scope (note only, do not do)

- Firmware: after the fit, BME280 temperature and humidity in firmware change from `raw * factor` to `a + b * raw`, per node. Do this in a separate task, after the data is collected. Do not edit `.ino` files now.
- Sections for SCT-013, MPU6050, airflow, and the missing 3.1.10.1 (DS18B20) are separate tasks.

## Done when

- The `.md` contains one BME280 section (3.1.10.2) with the text above, and no leftover references to the old 3.1.10.3 (humidity) section or salt solutions.
- Later sections and tables are renumbered consistently, and the closing note matches.
- No p-values, confidence intervals, uncertainty budgets, or hysteresis appear in the BME280 section.
- `[TO CONFIRM]` placeholders are left in for the reference model and accuracy.
- No other file is changed. Report any place where the existing text did not match what this plan assumed instead of improvising.
