# Plan: MPU6050 bring-up check firmware (firmware 1 of 2)

**Author:** Claude (planner). **Implementer:** the researchers (they write the firmware themselves). **Date:** 2026-12-07.

## Goal

A small sketch that answers one question before any calibration: is the MPU6050 on the vibration node powered, detected, and giving live, plausible 3-axis acceleration? It matches the "Sensor Setup" step of the offset correction procedure in the proposal draft (powered, detected, plausible readings on all three axes).

## Where

`codes/calibration/mpu6050_check/mpu6050_check.ino` (the sketch folder name must equal the `.ino` name). Uses the vendored `Adafruit_MPU6050` and `Adafruit_Sensor` libraries already under `codes/calibration/libraries/`. No ESP-NOW, no WiFi: serial only.

## Hardware

ESP32-C3 Super Mini with the MPU6050 only (see `experiment/vibration_node_schematic.svg`): SDA GPIO8, SCL GPIO9, AD0 to GND (address 0x68), VCC from 3V3. Serial monitor 115200.

## Behaviour

1. `Wire.begin(8, 9)` explicitly; do not rely on defaults.
2. Try `mpu.begin(0x68)`. If it fails, run an I2C scan over 0x08–0x77 and print every address that answers (0x69 means AD0 is high; nothing means wiring or power), then halt with a repeating message.
3. On success set the range and filter from two constants at the top of the file: `ACCEL_RANGE = MPU6050_RANGE_4_G` and `FILTER_BW = MPU6050_BAND_44_HZ`. These are the decided settings (2026-12-07) and must be identical in the offset sketch and the data-collection firmware; change them in all three places together. Do not copy them from the old sketches, which disagree with each other (±2 g and ±4 g, both with 21 Hz).
4. Read at 100 Hz (changed from 10 Hz on 2026-12-08; verdict once per 100 samples). Print one line per sample: `ax,ay,az` in m/s², then `|a|`.
5. Once per second print a verdict line from the last 10 samples:
   - **NO DATA** if any value is NaN or all three axes are exactly 0.
   - **STUCK** if an axis has identical values for all 10 samples (a live sensor shows noise).
   - **IMPLAUSIBLE** if the mean `|a|` is outside 9.81 ± 1.5 m/s² (valid only while the board is still).
   - **OK** otherwise.
6. Print the three axes' mean over the last second, so the user can tilt the board and see which axis follows gravity (a quick axis-identity check: the axis pointing up should read about +9.8).

## Constraints

- Serial output only. No pressure, voltage, or power channels.
- Provisional constants stay as they are elsewhere; this sketch does not apply any bias.

## Done when

- With the board still: verdict OK, `|a|` near 9.81, and the up-pointing axis near +9.8 when tilted onto each of X, Y, Z.
- With SDA or VCC unplugged: the sketch reports the failure and the scan result instead of hanging silently.
- A knock on the board makes the readings jump on all three axes.
