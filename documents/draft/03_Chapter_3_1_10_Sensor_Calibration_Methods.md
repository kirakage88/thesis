# 3.1.10 Sensor Calibration and Validation

This subsection specifies the calibration and validation procedures for the sensors whose outputs are used as model features. **Section 3.1.10.1 (DS18B20 temperature) is the reference implementation of the protocol and is not repeated here**; the subsections below apply the same structure — setup and inspection, level-wise procedure, error analysis, regression calibration, pre-specified acceptance criteria, data recording, and interpretation — to the remaining sensors.

**Scope.** Only sensors that contribute features to the 20-feature window vector are calibrated:

| Sensor | Quantity | Feature group |
|---|---|---|
| BME280 | Ambient temperature, relative humidity | Ambient (4 features) |
| DS18B20 ×3 | Inlet, outlet, coil temperature | Thermal (8 features, including ΔT) |
| SCT-013-030 | Compressor/fan current | Current (3 features) |
| MPU6050 | Three-axis acceleration | Vibration (3 features) |
| DIY airflow sensor (conditional) | Airflow velocity | Airflow (2 features) |

Barometric pressure and supply voltage are **not** model features and are therefore excluded from calibration.

**Common protocol.** Every procedure follows the same sequence:

1. **Setup and inspection.** Confirm the sensor is detected, configured consistently, and producing plausible readings; allow warm-up and stabilization before logging.
2. **Levels.** Use at least four temperature/current/airspeed levels spanning the intended operating range, of which **at least three are used to fit the calibration and one is withheld** as an independent validation level.
3. **Paired readings.** At each level, record at least 30 paired readings (sensor and reference) spaced 10–15 s apart, after the level has stabilized. Readings taken during settling are discarded.
4. **Error analysis.** Compute the mean, mean absolute error (MAE), repeatability (standard deviation of repeated readings at a fixed level), and stability (drift over the logging window).
5. **Calibration.** Fit a linear model of the form `reference = a + b × raw` and report `a`, `b`, `R²`, the residual standard error, and the 95% confidence intervals. The corrected reading is `corrected = a + b × raw`.
6. **Held-out validation.** Evaluate the corrected readings at the withheld level against the same acceptance criteria; the calibration is accepted only if it generalizes to that unseen level.
7. **Decision.** Apply the pre-specified acceptance criteria below and record pass/fail with the supporting statistics.

**Note on sample independence.** Repeated readings at a fixed level are autocorrelated (the level does not change between readings), so `n` overstates the effective sample size. For this reason the regression is fitted on **all individual paired readings**, not on level means, and uncertainty is reported accordingly. The p-value of the slope is reported only as a check that the sensor tracks the reference; it is **not** evidence of accuracy — accuracy is judged by the MAE and the held-out error.

**Uncertainty budget.** For each sensor the dominant uncertainty components are listed alongside the procedure. Components are combined by root-sum-square (RSS) and the combined uncertainty is reported with the acceptance result. A calibration is only meaningful when the reference uncertainty is smaller than the target tolerance (ideally by a factor of 3–4).

**Decision rule.** Unless a subsection states otherwise, a sensor passes when (i) the held-out level satisfies the tolerance, and (ii) at least 95% of all individual readings satisfy the tolerance. All acceptance thresholds below are **recommended values to be confirmed before testing** against the manufacturer's datasheet and the project's measurement requirements; they must not be adjusted after looking at the results.

The BME280 and the SCT-013 follow the simplified comparisons in Sections 3.1.10.2 and 3.1.10.3. The MPU6050 has no reference sensor and receives an offset correction only (Section 3.1.10.4). The airflow sensor procedure is being revised separately.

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

MAE = (1/n) · Σ(i = 1…n) |x_i − x_i^ref|

where `x` is the BME280 reading (temperature in °C or relative humidity in %RH) and `x^ref` is the paired reference reading.

### Calibration

For each channel, regress the reference reading on the raw BME280 reading using all paired readings from the three levels:

x^ref = a + b · x^raw

The corrected reading is

x_c = a + b · x^raw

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

## 3.1.10.3 Validation Procedure for the SCT-013 Current Sensor

The purpose of this experiment is to check the SCT-013-030 current transformer together with its acquisition circuit and the ESP32-C3 firmware against a reference power meter, and to derive a linear correction for the measured RMS current before the readings are used in the current feature group. Only one electrical node is deployed, so a single **CT-and-node pair** is tested. The transformer ratio, the bias resistors, and the ADC gain are specific to that assembly, and the fitted correction applies to it alone.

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

Report `a`, `b`, and `R²` for the CT-and-node pair. The correction is valid only within the current range covered by the levels and shall not be applied outside it. Because only three levels are used and no level is withheld, the corrected errors at each level are reported as a check but are not an independent validation.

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

*Table 3.13 Format table for SCT-013 current validation.*

### Interpretation of Results

The CT-and-node pair passes when the corrected readings meet the accuracy tolerance at all three loaded levels and the repeatability and drift criteria are met. If it fails, the clamp closure, the bias circuit and its supply pin, the ADC pin and attenuation, the sampling timing, and the settling time shall be examined and the test repeated.

The calibration holds for resistive loads (power factor approximately 1) within the tested current range, and for the specific firmware, bias circuit, and CT-and-node pair tested. Inrush current and distortion from the compressor are covered only by the real-unit check. If mains testing is not permitted, a low-voltage alternating supply with the conductor passed through the CT several times (the CT then reads that many times the current) is an alternative.

---

## 3.1.10.4 Offset Correction Procedure for the MPU6050 Accelerometer

The purpose of this experiment is to determine and remove the stationary offset of the three accelerometer axes of the MPU6050, so that all three axes read zero when the sensor is at rest in its mounting orientation. No reference vibration sensor is available, so this is an offset correction only. It is not a validity experiment, and it does not establish the accuracy of the vibration measurement.

### Sensor Setup

The MPU6050 shall be placed sideways against a rigid surface that is free from vibration, in the same orientation as on the indoor unit, with the +Z axis pointing outward, away from the right side of the unit, and the cable pointing downward. The accelerometer range `[TO CONFIRM: for example ±2 g]` and the digital low-pass filter setting `[TO CONFIRM]` shall be the same as in data collection. The sensor shall be powered for at least 5 minutes before logging.

### Procedure

- Confirm that the sensor is in its mounting orientation and that nothing touches the sensor or its cable.
- Record 200 stationary samples of the three axes.
- Compute the mean of each axis.

### Offset Computation

With the sensor stationary in its mounting orientation, the offset of each axis is its mean reading, so that all three corrected axes read 0 m/s² at rest. This removes both the sensor bias and the gravity component:

$$b_x = \bar{a}_x, \qquad b_y = \bar{a}_y, \qquad b_z = \bar{a}_z$$

The corrected reading of each axis is the raw reading minus its offset:

$$a_c = a_{raw} - b$$

### Check After Correction

The offsets are applied and a second set of 200 stationary samples is recorded in the same position. The corrected means are reported against 0 m/s² on all three axes. This check confirms that the offsets were applied correctly; it is not an independent validation.

The offsets are determined in the mounting orientation. A small difference in mounting angle can leave a residual on any axis, so the mean of each 10-second window is removed from each axis before the vibration features are computed.

### Data Recording

| Axis | Expected (m/s²) | Mean before (m/s²) | Offset (m/s²) | Mean after (m/s²) |
|---|---|---|---|---|
| X | 0 | | | |
| Y | 0 | | | |
| Z | 0 | | | |

*Table 3.14 Format table for MPU6050 offset correction.*

### Limitation

A single position cannot separate the sensor offset from the gravity component, and the offsets apply only to the orientation in which they were determined. The scale of each axis and its response to vibration are not checked. The vibration features are therefore interpreted as relative indicators for comparing readings from the same node and mounting, not as validated vibration measurements.

---

## 3.1.10.5 Validation Procedure for the Airflow Sensor (Conditional)

The purpose of this experiment is to validate the accuracy, repeatability, and linearity of the DIY airflow sensor. This channel is conditional: the procedure is executed only if the sensor is built, and the hypotheses that depend on it (H3 and RQ3) are dropped and documented as a limitation if it fails validation.

### Sensor Setup and Preliminary Inspection

The DIY airflow sensor and the reference anemometer shall be placed at the same point in a duct or open-jet rig with stable airflow. The sensor shall be checked for detection and for a plausible, monotonic response to airflow before the run begins.

### Procedure

**Airspeed levels.** Use at least five levels spanning the expected range, for example 0, 0.5, 1, 2, 3, and 4 m/s, plus a held-out validation level at 1.5 m/s.

At each level:

- Set the airflow and allow it to stabilize; confirm the reference anemometer is steady.
- Record 30 paired readings (sensor and reference), spaced 10–15 s apart.
- Record the air temperature, since the sensor's response may be temperature-dependent.
- Note turbulence or positioning sensitivity.

### Data Processing and Error Analysis

Mean airspeed:

V_mean = (1/n) · Σ(i = 1…n) V_i

Mean absolute error:

MAE = (1/n) · Σ(i = 1…n) |V_i − V_i^ref|

### Calibration and Post-Calibration Validation

Fit the sensor's transfer function — linear where appropriate, polynomial if the response is nonlinear:

V^ref = a + b · V^raw

with corrected airspeed

V_c = a + b · V_r

Report the coefficients, `R²`, the residual standard error, and the 95% confidence intervals. Apply the correction to the withheld level and report its error.

### Validation Criteria

| Validation parameter | Acceptance criterion |
|---|---|
| Sensor functionality | Sensor is detected and responds monotonically to airflow. |
| Measurement accuracy | \|error\| ≤ 10% of reading or ±0.2 m/s, whichever is larger. |
| Repeatability | Standard deviation at a fixed level ≤ 5% of reading. |
| Linearity | `R²` ≥ 0.99 or a stated polynomial fit with no systematic residual. |
| Post-calibration performance | Corrected error within tolerance at the fitted levels. |
| Intermediate-airspeed performance | Corrected error within tolerance at the withheld level. |

**Uncertainty budget.** Reference anemometer accuracy (typically ±3–5%), probe positioning and turbulence, sensor drift, and temperature dependence.

### Data Recording

| Reading | Reference (m/s) | Raw (m/s) | Absolute Error (m/s) |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| … | | | |
| 30 | | | |
| Mean / MAE | | | |

*Table 3.15 Format table for airflow sensor validation.*

### Interpretation of Results

The airflow channel passes when it satisfies the accuracy, repeatability, and linearity criteria and when the corrected reading satisfies the tolerance at the withheld level. If it fails, the sensor design, positioning, and reference anemometer placement shall be examined. Because the channel is conditional, a failed validation is reported as a limitation and the dependent hypotheses are dropped rather than replaced with a substitute measurement.

---

*Note. Tables 3.12–3.15 are provisional and should be renumbered to follow the finalized DS18B20 table (Table 3.11) in the main thesis file.*
