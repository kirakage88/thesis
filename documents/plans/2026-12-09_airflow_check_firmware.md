# Airflow sensor check firmware (2026-12-09)

**File:** `codes/calibration/airflow_check/airflow_check.ino`

**Purpose:** bring-up check of the ZTS-3000-FSJT-V05 and its divider. Prints voltage and calculated airspeed. No ESP-NOW and no calibration correction.

- Wiring: `experiment/airflow_node_schematic.svg`. Signal through two 10 kΩ resistors to GPIO3 (ADC1; pin still to be confirmed).
- Read with `analogReadMilliVolts`; average 20 samples, 5 ms apart, for each 10 Hz output line.
- Sensor volts = 2 × pin volts. Speed (m/s) = 6 × sensor volts (0 to 30 m/s over 0 to 5 V).
- Serial 115200, CSV: `pin_V,sensor_V,speed_m_s`.
- Readings are printed raw, including those below the 0.4 to 0.8 m/s starting speed. A warning is printed if the pin exceeds 2.6 V.

**Done when:** it compiles for ESP32-C3, reads near 0 with still cups, and rises as the cups spin. Check `sensor_V` against a multimeter on the signal wire.

## Change 2026-12-09: capture on command

The continuous 10 Hz printout is replaced: send `s` to get 100 samples at 10 Hz (columns `t_ms,pin_V,pin_min_V,pin_max_V,sensor_V,speed_m_s`, ending with `END`). `capture_airflow.ps1` saves them to `calibration/airflow/checks/` (moved there 2026-12-11). The min and max columns are there to examine the noise.

`codes/calibration/airflow_live/` (2026-12-09) is a separate live view: speed and sensor volts at 10 Hz, no command needed, readable in the Serial Plotter.
