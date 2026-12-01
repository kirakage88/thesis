# Plan: Rewrite the airflow validation procedure (Section 3.1.10.5)

**Author:** Claude (planner). **Implementer:** Opencode. **Date:** 2026-11-30.
**Status:** ON HOLD, do not implement. The sensor is now the ZTS-3000-FSJT-V05 (not a DIY design) and the fan distance is about 3 m. The current text is in `documents/draft/03_Chapter_3_1_10_5_Airflow_Sensor_Validation.docx`; the replacement text below is out of date.

## Goal

Replace the current airflow section (3.1.10.5: five or more levels, a held-out level, confidence intervals, uncertainty budget) in `documents/draft/03_Chapter_3_1_10_Sensor_Calibration_Methods.md` with a **simplified comparison** in the same style as Sections 3.1.10.2 (BME280) and 3.1.10.3 (SCT-013). It produces a correction equation with R² and a simple pass/fail. It is not a hypothesis test.

## Decisions

- The channel stays **conditional**. The procedure runs only if the sensor is built.
- **Levels:** no flow plus 3 airspeed levels. No held-out level.
- **Reference:** a handheld anemometer; model and accuracy are `[TO CONFIRM]`.
- **Flow source:** a dedicated JisuLife handheld fan with five speed settings. Speeds **1, 3, and 5** are the three levels. The exact model number is `[TO CONFIRM]`.
- **Rig:** open jet, no duct. The fan is fixed on a stand, and sensor and reference are measured at the same marked point in front of it.
- The DIY sensor's design and output are not specified anywhere in the repo. Leave them as `[TO CONFIRM]`. Do not invent a sensing principle, pin, or circuit.
- Tolerances carry over from the current section (±10 % or ±0.2 m/s; repeatability ≤ 5 %).
- No p-values, confidence intervals, or formal uncertainty budget. R² is not a pass/fail criterion.

## Files to change

Only `documents/draft/03_Chapter_3_1_10_Sensor_Calibration_Methods.md`. Do not edit the `.docx`, any `.ino`, or `documents/notes/`.

## Changes

### 1. Replace section 3.1.10.5

Delete everything from `## 3.1.10.5 Validation Procedure for the Airflow Sensor (Conditional)` up to (not including) the closing italic note about table numbering (keep the `---` before that note). Insert the text below. Keep the section number and **Table 3.15**.

---

## 3.1.10.5 Validation Procedure for the Airflow Sensor (Conditional)

The purpose of this experiment is to check the DIY airflow sensor against a reference anemometer and to derive a correction for its airspeed reading before it is used in the airflow feature group. This channel is conditional: the procedure is executed only if the sensor is built.

### Reference Instrument

The reference is a handheld anemometer `[TO CONFIRM: model and type]`. Its stated accuracy is `[TO CONFIRM: ±__ % of reading, ±__ m/s]`, taken from the manufacturer's specification. Its lowest measurable airspeed `[TO CONFIRM]` shall be below the lowest level used. The reference should be clearly more accurate than the tolerance below; if it is not, the tolerance is widened to match and the section states so.

### Sensor Setup and Preliminary Inspection

The sensor `[TO CONFIRM: sensing principle, output signal, ADC pin, supply voltage]` shall run with the deployment firmware at 10 Hz output, and it shall be allowed to warm up before logging `[TO CONFIRM: duration]`. The firmware and the circuit shall be fixed before the calibration starts; if either is changed afterwards, the calibration shall be repeated. The sensor shall be checked for a plausible zero reading and for a reading that rises as the airspeed rises.

The airflow source is a JisuLife handheld fan `[TO CONFIRM: model number]` with five speed settings, used only for this test. It is fixed on a stand and blows toward a marked measuring point on its center line at a fixed distance `[TO CONFIRM: distance]`. The sensor and the reference anemometer are measured at that point and in the same orientation to the flow. If both do not fit without disturbing each other, they are placed there one after the other at an unchanged fan setting. The fan shall be fully charged before the session, because its speed may fall as the battery drains. The test shall be done in a room without other drafts.

### Procedure

**Levels.** Use a no-flow level and three airspeed levels in one session:

| Level | Fan setting | Approx. airspeed |
|---|---|---|
| 0 | off | 0 m/s |
| 1 | speed 1 | `[TO CONFIRM]` |
| 2 | speed 3 | `[TO CONFIRM]` |
| 3 | speed 5 | `[TO CONFIRM]` |

The three levels shall cover the airspeed measured at the supply outlet of the evaporator units `[TO CONFIRM]`; if they do not, the distance to the measuring point shall be changed before data collection.

At each level:

- Set the fan and wait until the reference reading is steady.
- Record 30 paired readings (sensor and reference), spaced 10 to 15 seconds apart. Read the reference at the moment the node prints its value.
- Record the air temperature at the start and end of the level.

### Data Processing and Error Analysis

For each level, compute the mean error and the mean absolute error (MAE):

$$\mathrm{MAE} = \frac{1}{n}\sum_{i=1}^{n}\left|V_i - V_i^{\mathrm{ref}}\right|$$

where $V_i$ is the sensor reading and $V_i^{\mathrm{ref}}$ the paired reference reading, both in m/s. Repeatability is the standard deviation of the 30 readings at a fixed level; it includes the turbulence of the fan jet as well as the noise of the sensor. The no-flow readings are used to report the zero offset and noise.

### Calibration

Regress the reference airspeed on the raw reading using all paired readings from the three flow levels:

$$V^{\mathrm{ref}} = a + b\,V^{\mathrm{raw}}$$

The corrected reading is

$$V_c = a + b\,V^{\mathrm{raw}}$$

Report `a`, `b`, and `R²`. The correction is valid only within the airspeed range covered by the levels and shall not be applied outside it. Because only three levels are used and no level is withheld, the corrected errors at each level are reported as a check but are not an independent validation.

The linear form assumes that the raw reading is approximately proportional to airspeed. If the sensor's response is known to be nonlinear `[TO CONFIRM from the sensor design]`, the form of the transfer function and the additional levels it needs shall be fixed before data collection.

### Validation Criteria

| Parameter | Acceptance criterion `[provisional]` |
|---|---|
| Sensor functionality | Plausible zero reading, and the reading rises with airspeed across the levels. |
| Accuracy | Corrected error within ±10 % of reading or ±0.2 m/s, whichever is larger, for at least 95 % of readings at each flow level. |
| Repeatability | Standard deviation at a fixed level ≤ 5 % of reading. |
| Zero offset and noise | Reported; not a pass/fail criterion. |

The tolerances are provisional and are confirmed once the reference accuracy is known.

### Data Recording

| Level | Reading | Reference (m/s) | Raw (m/s) | Absolute Error (m/s) |
|---|---|---|---|---|
| No flow | 1 | | | |
| | … | | | |
| | 30 | | | |
| | Mean / SD | | | |
| Level 1 | 1 | | | |
| | … | | | |
| | 30 | | | |
| | Mean / MAE | | | |
| Level 2 | 1 | | | |
| | … | | | |
| | 30 | | | |
| | Mean / MAE | | | |
| Level 3 | 1 | | | |
| | … | | | |
| | 30 | | | |
| | Mean / MAE | | | |

*Table 3.15 Format table for airflow sensor validation.*

### Interpretation of Results

The sensor passes when the corrected readings meet the accuracy tolerance at all three flow levels and the repeatability criterion is met. If it fails, the sensor design, its position and orientation in the jet, the warm-up time, the fan battery, and room drafts shall be examined and the test repeated. A channel that still fails is reported as a limitation, and the hypotheses that depend on it (H3 and RQ3) are dropped rather than replaced with a substitute measurement. The calibration holds only for the tested airspeed range, sensor orientation, firmware, and circuit; it checks the point airspeed and does not measure the total airflow rate of a unit.

---

### 2. Update the intro sentence

The sentence

> The BME280 and the SCT-013 follow the simplified field comparisons in Sections 3.1.10.2 and 3.1.10.3; the remaining sensors are being revised to the same simplified approach.

becomes

> The BME280, the SCT-013, and the airflow sensor follow the simplified comparisons in Sections 3.1.10.2, 3.1.10.3, and 3.1.10.5; the MPU6050 is being revised to the same simplified approach.

## Out of scope

- Building the sensor, writing its firmware, or applying `a + b * raw` in firmware.
- The MPU6050 section (3.1.10.4).
- What happens to H1a and H2b if the sensor fails. The researchers decide this separately.

## Done when

- The `.md` has one 3.1.10.5 section with the text above, and no leftover five-level list, held-out 1.5 m/s level, confidence intervals, `R² ≥ 0.99` criterion, or uncertainty budget in it.
- The intro sentence is updated; table numbers and the closing note are unchanged.
- All `[TO CONFIRM]` placeholders remain.
- No other file is changed. Report any place where the existing text did not match this plan instead of improvising.
