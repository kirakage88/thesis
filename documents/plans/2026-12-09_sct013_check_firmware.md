# SCT-013 current sensor check firmware (2026-12-09)

**File:** `codes/calibration/sct013_check/sct013_check.ino` (no capture script: copy the output from the Serial Monitor).

**Purpose:** bring-up check of the SCT-013-030, its bias circuit and the ADC reading on an ESP32-C3 Super Mini. Prints the bias level, the AC swing and the calculated RMS current. No ESP-NOW and no calibration correction (the fit against the reference power meter is draft 3.1.10.3, done later).

- Wiring: `experiment/current_node_schematic.svg`. R1/R2 10 kΩ bias from 3V3, C1 10 µF, R3 1 kΩ from the jack tip to **GPIO1 (ADC1_CH1)**, sleeve to the bias node, ring open. The pin is still "TO CONFIRM" in the draft; keep it a single `const int CT_PIN` at the top.
- Sampling: about 1 kHz, paced by a fixed 1 ms schedule (`micros()` or an `esp_timer`), reading with `analogReadMilliVolts(CT_PIN)`. Set the attenuation to 11 dB (`analogSetPinAttenuation`).
- One output line per window of **100 samples (100 ms = 6 mains cycles at 60 Hz)**, so 10 Hz output as in the draft.
- Per window: `mean_mV` (the bias), `min_mV`, `max_mV`, remove the mean from each sample, `rms_mV` = RMS of the mean-removed samples, `I_rms_A` = `rms_mV / 1000 * 30.0` (k = 30 A / 1 V).
- Discard the first 5 s after power-up while C1 settles (print `SETTLING` then start).
- Serial 115200, two modes chosen by one character. Starts in live mode after the settling time.
  - `l` live: one line every 100 ms (`mean_mV,min_mV,max_mV,rms_mV,I_rms_A`, `CLIP` or `BIAS?` appended when triggered) until `x` is sent.
  - `r` record: 100 windows (10 s) stored and printed at once, columns `t_ms,mean_mV,min_mV,max_mV,rms_mV,I_rms_A`, ending with `END`; copied from the Serial Monitor.
- Warnings in the printout: `CLIP` if `max_mV` > 2450 or `min_mV` < 100 (ADC range exceeded); `BIAS?` if `mean_mV` is outside 1500 to 1800.

## Constraint to flag, not fix here

With a 3V3 bias the 11 dB range tops out near 2.5 V, which leaves about 0.85 V of positive swing. A 1 V RMS output peaks at 1.41 V, so the reading clips above about **18 A RMS** (0.6 V RMS). A split-type compressor is usually below this, but check the rated current of the units to be measured. If a unit exceeds it, the options are a lower-gain divider or an external ADC; decide with the researchers, do not change the circuit silently.

## What to run on the board

1. No clamp on any conductor (or clamp on an unloaded cord): `mean_mV` near 1650, `rms_mV` near 0; this gives the noise floor.
2. Clamp one conductor of a line-splitter cord with a known resistive load (kettle, heater), read `I_rms_A` against the plug-in meter. Rough agreement only; the formal fit is a later task.
3. Check that clamping both conductors of the cord reads about 0 (opposite currents cancel). If it does not read 0, the clamp is on the wrong place.

## Done when

It compiles for the ESP32-C3 (core 3.3.12), prints `mean_mV` near 1650 with no load, `I_rms_A` near 0 with no load, and rises with load; a capture CSV is saved to `calibration/`. Safety: the load circuit is mains voltage; the CT clamps only the insulated cord, supervised, no mains wiring opened (draft 3.1.10.3).

## Not decided

- Whether the final firmware samples with a hardware timer ISR or a task; the check sketch only needs the 1 ms pacing.
- The reference meter model and its accuracy (draft `[TO CONFIRM]`).
