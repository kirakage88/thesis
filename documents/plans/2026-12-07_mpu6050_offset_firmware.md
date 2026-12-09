# Plan: MPU6050 offset correction firmware (firmware 2 of 2)

**Author:** Claude (planner). **Implementer:** the researchers. **Date:** 2026-12-07.

## Source procedure

The "Offset Correction Procedure for the MPU6050 Accelerometer" section in `Thesis II Proposal Draft.docx` (just before 3.1.10; the draft's heading is still in the 3.1.6.X / 3.1.9 area and Table 3.19). It is an offset correction only: no reference vibration sensor exists, so it is not a validation and says nothing about scale or frequency response. `documents/plans/2026-12-01_mpu6050_calibration_section.md` (six-position, offset and scale) is **superseded and must not be implemented**.

Procedure as written in the draft:

- Place the MPU6050 sideways against a rigid vertical surface, in the same orientation as on the indoor unit: **+X up, +Z pointing outward, +Y toward the front**. Same range and filter as data collection. Power on at least 5 minutes before logging.
- Record 200 stationary samples of the three axes. Compute the mean of each axis.
- Revised 2026-12-07: expected values are 0 on all three axes, so gravity is removed with the X offset. The offset of each axis is mean minus expected. Corrected reading = raw minus offset.
- Check: apply the offsets, record a second 200 samples in the same position, and report the corrected means against the expected values. This only confirms the offsets were applied; it is not independent validation.
- Offsets hold only for this orientation. In analysis, the mean of each 10-s window is removed from each axis before the vibration features, so a small mounting-angle residual does not reach the features. (That is analysis code, not part of this firmware.)

## Where

`codes/calibration/mpu6050_offset/mpu6050_offset.ino`. Raw capture files go in `calibration/` (the folder at the repo root). Serial only, 115200.

## Constants (top of file)

- `ACCEL_RANGE = MPU6050_RANGE_4_G`, `FILTER_BW = MPU6050_BAND_44_HZ`: decided 2026-12-07, identical to the check sketch and the data-collection firmware. Offsets are valid only for these settings, so a change in any one of the three sketches means re-running this calibration. Do not copy from the old sketches.
- No gravity constant is needed: gravity is contained in the X offset.
- `N_SAMPLES = 200`, `SAMPLE_PERIOD_US = 10000` (100 Hz, matching the vibration channel; the draft does not fix a rate for this test).
- `WARMUP_S = 300`.
- Expected vector `{0, 0, 0}`.

## Behaviour (serial-command driven)

1. Boot: init as in the check sketch (explicit I2C pins 8 and 9, address 0x68). Print the orientation instruction and the warm-up countdown; ignore commands until warm-up ends (a `skip` command may shorten it for bench tests, and the output must mark that the warm-up was skipped).
2. Command `r` (record before): sample on a fixed 10 ms timer using `micros()`, not `delay()`. Print each sample as a CSV row with header `stage,i,t_us,ax_raw,ay_raw,az_raw`, stage `before`. Compute the mean (and, for information, the standard deviation) of each axis. Print the offsets `b = mean − expected`, and a paste-ready block:
   `const float AX_OFFSET = …; const float AY_OFFSET = …; const float AZ_OFFSET = …;` with 6 decimals.
3. Command `c` (check after): apply the offsets held in RAM, record 200 more samples, print rows with stage `after` and the corrected means next to the expected values and the residual per axis. Fill the Table 3.19 columns: expected, mean before, offset, mean after.
4. Command `a` (abort/reset) returns to the waiting state. Offsets are not saved to flash; they live in RAM and are copied from the printed block, so a power cycle forgets them.
5. Sanity guard: if the Z or Y mean exceeds 3 m/s², or the X mean is below 7 m/s², print a warning that the sensor is probably not in the +X-up orientation, and still print the numbers (no hidden rejection).

## Logging

The existing `codes/python/machine learning/capture_mpu6050.py` waits for the `ax_raw,...` header and writes 200 samples, so it will not fit the two-stage `stage,i,...` format as is. Either capture with the Arduino serial monitor and save the output, or adapt a copy of the script (kept under `calibration/`) to read until both stages are complete. Output file name pattern stays `mpu6050_offset_<timestamp>.csv`.

## Constraints

- Do not change the offset constants used by any other firmware until this run has produced results; then replace the old biases (`-0.005124`, `-0.265409`, `0.379842`) in the new firmware only, and record the date and CSV name.
- No gyroscope handling.
- Serial only; no pressure, voltage, or power channels.

## Done when

- A run at +X up gives offsets for all three axes, a printed paste-ready constants block, and an "after" check whose corrected means are near (0, 0, 0).
- The raw CSV of both stages is saved in `calibration/`.
- The sample timing from `t_us` is 10 ms ± a few hundred microseconds, so the 100 Hz assumption holds.
