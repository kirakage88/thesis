# Plan: BME280 calibration firmware, 2026-12-14

**File:** `codes/calibration/bme280_calibration/bme280_calibration.ino`
**Procedure:** proposal draft, Section 3.1.9.2 (ambient node: ESP32-C3 Super Mini, BME280 at 0x76, SDA GPIO8, SCL GPIO9).

- Three levels chosen with `L1` (air-conditioned room), `L2` (classroom), `L3` (open-air canteen); 30 paired readings each.
- One command per reading: the reference temperature and humidity, e.g. `24.6 55`. The node reads the BME280 at that moment.
- Raw BME280 values only (no old correction factors).
- Wi-Fi radio on, so self-heating is comparable with field use.
- Readings are saved to flash (NVS) after every change, because the session moves between locations and the board may restart. `reset` erases them.
- `c`: per channel `ref = a + b * raw` on all paired readings; table, mean error, MAE, SD of (BME280 - reference), a, b, R^2; pass = corrected error within 0.5 C / 3 %RH for at least 95 % of readings at each level and SD at most 0.3 C / 2 %RH. Warns if the level means span less than 5 C (lowered from 8 C on 2026-12-15, after the run) or 15 %RH.
- Other commands: `m` live readings, `u` undo, `clear`, `p` print stored rows, `s` status, `reset`.

**Done when:** it compiles with ESP32 core 3.x. The final fit is repeated in R once data exists.
