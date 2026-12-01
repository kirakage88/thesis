# Plan: Rewrite the SCT-013 calibration procedure (Section 3.1.10.3)

**Author:** Claude (planner). **Implementer:** Opencode. **Date:** 2026-11-25.
**Status:** ready to implement.

## Goal

Replace the current SCT-013 section (3.1.10.3, six levels plus a held-out level, series multimeter reference, strict statistical criteria) in `documents/draft/03_Chapter_3_1_10_Sensor_Calibration_Methods.md` with a **simplified bench comparison** in the same style as the BME280 section (3.1.10.2). The calibration only needs a correction equation, with R² reported, and a simple pass/fail. It is not a hypothesis test.

## Decisions already made (do not change)

- **Sensor:** SCT-013-030 (30 A / 1 V, **voltage output, burden resistor built in**). No external burden resistor.
- **Reference instrument:** a plug-in power meter that shows W and V (and A if available). Reference current is `I_ref = P / V`, computed **per reading**. If the meter shows amps directly, use that instead and drop the computed columns. The multimeter-in-series method is dropped. Meter model and accuracy are placeholders marked `[TO CONFIRM]`.
- **Load and wiring:** wall outlet → plug-in meter → line-splitter cord → resistive load (lamps, heater). The CT clamps **one** conductor in the split section, never both.
- **Levels:** no-load plus 3 resistive levels. No held-out level. The corrected errors are reported as a check, not as an independent validation.
- **Acquisition circuit (per CT-and-node pair):** two equal resistors form a divider from 3V3 to GND; a capacitor holds the bias node; the CT sits between the bias node and the ADC pin through an optional series resistor.
- **Firmware under test:** sampling at least 1 kHz on an **ADC1** pin using `analogReadMilliVolts()`; mean-removed RMS over a whole number of mains cycles (100 ms = 6 cycles at 60 Hz); 10 Hz output. The firmware is **frozen before calibration**. Any change to sampling, window, attenuation, or the bias circuit voids the calibration.
- **Test each deployed CT-and-node pair separately.** The number of pairs is `[TO CONFIRM]`.
- No p-values, confidence intervals, formal uncertainty budget, or hypothesis-test decision rules in this section. R² is reported but is not a pass/fail criterion.
- Barometric pressure, voltage, and power are **not model features** (`AGENTS.md`). Power and voltage appear in this section only as quantities read from the **reference meter**, never as logged firmware features.

## Files to change

Only `documents/draft/03_Chapter_3_1_10_Sensor_Calibration_Methods.md`. Do **not** edit the `.docx` (the researchers will regenerate it), do **not** edit any `.ino`, and do **not** touch `documents/notes/`.

## Changes

### 1. Replace section 3.1.10.3

Delete everything from `## 3.1.10.3 Validation Procedure for the SCT-013 Current Sensor` up to (not including) `## 3.1.10.4 Validation Procedure for the MPU6050 Accelerometer`. Insert the section below in its place. Keep the section number (3.1.10.3) and the table number (**Table 3.13**). Keep the existing thesis style (`shall`, `$$` equations).

**Replacement text:**

---

## 3.1.10.3 Validation Procedure for the SCT-013 Current Sensor

The purpose of this experiment is to check the SCT-013-030 current transformer together with its acquisition circuit and the ESP32-C3 firmware against a reference power meter, and to derive a linear correction for the measured RMS current before the readings are used in the current feature group. The test is done on each **deployed CT-and-node pair** separately, because the transformer ratio, the bias resistors, and the ADC gain differ from unit to unit. The number of pairs tested is `[TO CONFIRM]`.

### Reference Instrument

The reference is a plug-in power meter `[TO CONFIRM: model]` that displays power and voltage (and current, if available). Its stated accuracy is `[TO CONFIRM: ±__ % power, ±__ % voltage]`, taken from the manufacturer's specification. The meter shall be rated for the local mains (230 V, 60 Hz). For the resistive loads used here the power factor is approximately 1, so the reference current for each reading is

$$I^{\mathrm{ref}} = \frac{P}{V}$$

computed from the simultaneous power and voltage readings. If the meter displays current directly, that value is used instead. The combined reference uncertainty is the root-sum-square of the power and voltage accuracies, and the tolerance below is wider than this by a clear margin.

### Sensor Setup and Preliminary Inspection

The SCT-013-030 outputs 1 V RMS at 30 A and has the burden resistor built in, so no external burden resistor is used. Its output swings above and below zero, so it is biased to mid-range before reaching the ADC:

| Part | Value | Connection |
|---|---|---|
| R1 | 10 kΩ | 3V3 to bias node |
| R2 | 10 kΩ | bias node to GND |
| C1 | 10 µF | bias node to GND (positive side to the bias node) |
| R3 | 1 kΩ (optional) | CT tip to the ADC pin, limits overshoot current |
| Jack sleeve (CT lead 1) | | bias node |
| Jack tip (CT lead 2) | | through R3 to ADC pin `[TO CONFIRM: GPIO1, ADC1_CH1]` |
| Jack ring (if present) | | not connected `[TO CONFIRM by continuity test]` |

The CT lead ends in a 3.5 mm audio plug, which connects to the node through a matching 3.5 mm jack (a breakout board or panel-mount socket) rather than by cutting the cable. The tip and the sleeve of the plug carry the signal. If the plug has a third contact (the ring), it shall be checked with a continuity test and left unconnected unless it is shown to be part of the winding. The divider shall be supplied from the 3V3 pin, not 5 V. The two CT leads are interchangeable because the signal is alternating. The ADC pin shall be on ADC1, because ADC2 is unreliable while the Wi-Fi radio used by ESP-NOW is active. Pins used by the MPU6050 and strapping pins shall be avoided `[TO CONFIRM against the board pinout]`. After power-up, the bias capacitor takes a few seconds to settle, and readings in that period shall be discarded.

The firmware shall sample at no less than 1 kHz using a hardware timer, read the pin with `analogReadMilliVolts()`, remove the mean of each window, and compute the RMS over a window that contains a whole number of mains cycles (100 ms, 6 cycles at 60 Hz), giving a 10 Hz current output:

$$I_{\mathrm{rms}} = k\sqrt{\frac{1}{N}\sum_{i=1}^{N}\left(v_i-\bar{v}\right)^2}, \qquad k = \frac{30\ \mathrm{A}}{1\ \mathrm{V}}$$

The firmware, the ADC attenuation, and the bias circuit shall be fixed before the calibration starts; if any is changed afterwards, the calibration shall be repeated. The sensor shall be checked for a near-zero reading with no load and for a response to load changes before the run.

### Safety

The load circuit is mains voltage. The line-splitter cord shall be inspected and insulated, no mains wiring shall be opened or cut, and the test shall be supervised. The CT clamps only the insulated cord and is never in contact with a live conductor.

### Procedure

**Levels.** Use a no-load level and three resistive-load levels in one session:

| Level | Example load | Approx. current at 230 V |
|---|---|---|
| 0 | no load | 0 A |
| 1 | two incandescent lamps (100 W each) | 0.9 A |
| 2 | heater, low setting | 2 to 3 A `[TO CONFIRM]` |
| 3 | heater, high setting | 4 to 5 A `[TO CONFIRM]` |

The levels shall be adjusted to cover the measured operating current of the evaporator units `[TO CONFIRM]`. The loads shall be resistive so that the power factor is approximately 1.

At each level:

- Connect the meter, the line-splitter cord, and the load as described, and clamp the CT on one conductor of the split section.
- Allow the load to settle until the meter reading is steady (several minutes for the heater).
- Record 30 paired readings (node and meter), spaced 10 to 15 seconds apart. Read the meter at the moment the node prints its value.
- For the no-load level, record 30 readings in the same way.
- Note the meter's voltage reading at each pair, because the mains voltage drifts.

**Drift check.** At one steady level, log the node for 30 minutes and compare the first and last 5 minutes.

### Data Processing and Error Analysis

For each level, compute the mean error and the mean absolute error (MAE):

$$\mathrm{MAE} = \frac{1}{n}\sum_{i=1}^{n}\left|I_i - I_i^{\mathrm{ref}}\right|$$

and the relative error of each reading:

$$\varepsilon_i = \frac{I_i - I_i^{\mathrm{ref}}}{I_i^{\mathrm{ref}}}\times 100\%$$

Repeatability is the standard deviation of the 30 readings at a fixed level. The **noise floor** is the standard deviation of the no-load readings, and the low-current floor is taken as three times this value. Readings below the floor shall not be used in the fit.

### Calibration

Regress the reference current on the raw reading using all paired readings from the three loaded levels:

$$I^{\mathrm{ref}} = a + b\,I^{\mathrm{raw}}$$

The corrected reading is

$$I_c = a + b\,I^{\mathrm{raw}}$$

Report `a`, `b`, and `R²` for each CT-and-node pair. The correction is valid only within the current range covered by the levels and shall not be applied outside it. Because only three levels are used and no level is withheld, the corrected errors at each level are reported as a check but are not an independent validation.

### Validation Criteria

| Parameter | Acceptance criterion `[provisional]` |
|---|---|
| Sensor functionality | Valid near-zero reading at no load, and the reading responds to load changes. |
| Accuracy | Corrected error within ±5 % of reading or ±0.1 A, whichever is larger, for at least 95 % of readings at each loaded level. |
| Repeatability | Standard deviation at a fixed level ≤ 2 % of reading. |
| Drift | Change in the mean between the first and last 5 minutes of the 30-minute run ≤ 2 %. |
| Noise floor | Reported (standard deviation of the no-load readings); not a pass/fail criterion. |

The tolerances are provisional and are confirmed once the reference accuracy is known. `R²` is reported for information only, because over a wide current range it is high almost regardless of accuracy.

### Real-Unit Check

One steady-state comparison shall be made on an actual evaporator unit, using a meter that displays current or power factor `[TO CONFIRM]`. The result is reported as agreement within ±10 %, not as a calibration, because the compressor is an inductive load with a power factor below 1 and its starting current is outside the range of this test.

### Data Recording

| Level | Reading | Ref power (W) | Ref voltage (V) | Ref current (A) | Raw (A) | Absolute Error (A) | Relative Error (%) |
|---|---|---|---|---|---|---|---|
| No load | 1 | | | | | | |
| | … | | | | | | |
| | 30 | | | | | | |
| | Mean / SD | | | | | | |
| Level 1 | 1 | | | | | | |
| | … | | | | | | |
| | 30 | | | | | | |
| | Mean / MAE | | | | | | |
| Level 2 | 1 | | | | | | |
| | … | | | | | | |
| | 30 | | | | | | |
| | Mean / MAE | | | | | | |
| Level 3 | 1 | | | | | | |
| | … | | | | | | |
| | 30 | | | | | | |
| | Mean / MAE | | | | | | |

*Table 3.13 Format table for SCT-013 current validation (one table per CT-and-node pair).*

### Interpretation of Results

A CT-and-node pair passes when the corrected readings meet the accuracy tolerance at all three loaded levels and the repeatability and drift criteria are met. If it fails, the clamp closure, the bias circuit and its supply pin, the ADC pin and attenuation, the sampling timing, and the settling time shall be examined and the test repeated.

The calibration holds for resistive loads (power factor approximately 1) within the tested current range, and for the specific firmware, bias circuit, and CT-and-node pair tested. Inrush current and distortion from the compressor are covered only by the real-unit check. If mains testing is not permitted, a low-voltage alternating supply with the conductor passed through the CT several times (the CT then reads that many times the current) is an alternative.

---

### 2. Update the intro sentence

In the intro, the sentence currently reading (around line 33)

> The BME280 follows the simplified three-level field comparison in Section 3.1.10.2; the remaining sensors are being revised to the same simplified approach.

becomes

> The BME280 and the SCT-013 follow the simplified field comparisons in Sections 3.1.10.2 and 3.1.10.3; the remaining sensors are being revised to the same simplified approach.

Do **not** otherwise edit the intro, the MPU6050 or airflow sections, or the table numbering (Tables 3.12 to 3.15 are unchanged).

## Out of scope (note only, do not do)

- Firmware: after the fit, the current output in firmware changes to `a + b * raw`, per node. Do this in a separate task after the data is collected. Do not edit `.ino` files now.
- The schematic figure for the bias circuit is drawn by the researchers (KiCad or Fritzing); the table above is the text description.
- Sections for DS18B20 (3.1.10.1), MPU6050, and airflow are separate tasks.

## Done when

- The `.md` contains one SCT-013 section (3.1.10.3) with the text above, and no leftover references to a series multimeter, six levels, a held-out 10 A level, `R² ≥ 0.999`, or a 2 % accuracy criterion.
- The intro sentence is updated and the table numbers are unchanged.
- No p-values, confidence intervals, or formal uncertainty budget appear in the SCT-013 section.
- `[TO CONFIRM]` placeholders are left in for the meter model and accuracy, the ADC pin, the number of pairs, and the load levels.
- No other file is changed. Report any place where the existing text did not match what this plan assumed instead of improvising.
