# Plan: ambient node firmware (2026-12-18)

First real node sketch. Replaces the fake counters of `espnow_test_sender` for node 1 only. Builds on `2026-12-07_receiver_data_collection.md` and `2026-12-17_logger_and_t4a_setup.md`; where they differ, this wins.

## Files
- `codes/experiment/ambient_node/ambient_node.ino` and `espnow_proto.h` (an identical copy of the test sketches' header).
- `codes/experiment/logger/trial_logger.py`: decode the real ambient packet, write `probes.csv`, fill the probe columns of `line.csv`.
- Uses the vendored `codes/experiment/libraries/` (Adafruit BME280, Unified Sensor, BusIO, OneWire, DallasTemperature).

## Behaviour
- Board: ESP32-C3 Super Mini. BME280 at 0x76 (SDA GPIO8, SCL GPIO9). DS18B20 probes A, B, C on GPIO10 with the addresses from `ds18b20_calibration`.
- ESP-NOW exactly as the test sender: channel 1, long range, 8.5 dBm, broadcast START, START reply, ABORT, numbered-command echo (used by the logger's connection check), resend until the receiver acknowledges.
- On START: 600 readings of (temperature, RH) at 10 Hz, reading k at START + k × 100 ms, 10 per packet, 60 packets, then stop.
- Probes: 12-bit, one conversion per second, always running (also while idle), so a value exists at START.
- **Raw values only.** No calibration constants, no barometric pressure, no voltage. The laptop applies calibration later.
- BME280 left at the library defaults (the same settings the calibration run used), so the calibration holds.

## Packet (version 1, node_id 1, 109 bytes)
Header (13 bytes, as the test protocol; `flags` now carries error bits: bit 0 BME280, bits 1 to 3 probes A to C), then:

| Bytes | Content |
|---|---|
| 80 | 10 × (temperature °C float, RH % float) |
| 12 | latest probe A, B, C as floats (NaN = no valid value) |
| 4 | time of that probe reading, int32 ms relative to START (negative = taken before START) |

## Real payload formats for the other nodes (so the logger decodes them when they are written)
All values raw: no calibration or offset, no pressure, voltage or power.

| Node | Per packet | Notes |
|---|---|---|
| 3 vibration | 25 x (ax, ay, az) as int16 raw counts | 8192 counts per g at +-4 g; offset applied on the laptop |
| 2 current | uploaded over Wi-Fi: 10 x RMS amps (float) per row | already implemented in the Wi-Fi test sketch with a counter |
| 4 airflow | 10 x airspeed m/s (float) | uncalibrated sensor formula; calibration on the laptop |

The logger runs one sensor alone with `--sensor <name>` (T4s) and prints a summary of the real readings.

## Decisions to confirm
- **Probe rate 1 Hz at 12-bit** (the open "probe rate" item). 9-bit would allow faster but is less precise.
- Probe values stay in each packet as the latest reading, so probes are about 1 per second, not tied to the 10 Hz grid.

## Done
Compiles; logger decodes a simulated real ambient packet into 600 samples plus probes. A bench check on the real board (BME280 and the three probes) is the researchers' step.
