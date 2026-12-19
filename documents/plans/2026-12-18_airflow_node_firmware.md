# Plan: airflow node firmware (2026-12-18)

Third real node sketch, same structure as `ambient_node` and `vibration_node`. Builds on `2026-12-18_ambient_node_firmware.md` and the airflow check/calibration sketches; where they differ, this wins.

## Files
- `codes/experiment/airflow_node/airflow_node.ino` and `espnow_proto.h` (identical copy). Built-in libraries only.

## Behaviour
- Board: ESP32-C3 Super Mini. ZTS-3000-FSJT-V05 signal on GPIO3 through the two 10 kΩ divider (ADC1, 12-bit, 11 dB), sensor on its own 12 V supply, grounds joined (`experiment/airflow_node_schematic.svg`).
- **Same conversion as the calibration run:** one reading = the mean of 20 ADC reads 5 ms apart over 100 ms; pin volts × 2 = sensor volts; × 6 = m/s (0 to 30 m/s over 0 to 5 V). The sample k is the mean over START + k × 100 ms to + 100 ms.
- On START: 600 samples at 10 Hz, 10 per packet, 60 packets, then stop.
- **Raw values only**: the uncalibrated speed in m/s as float. The calibration (`V_ref = a + b * V_raw`) is applied on the laptop. The previous calibration run failed its pass check, so no constants are in the sketch.
- `flags` bit 0 = the pin went above 2.6 V in this packet (divider or wiring fault).
- ESP-NOW, START, reply, ABORT, echo/status, resend: as the other nodes. Live view: latest speed and sensor volts.
- Known limit: the sensor output appears to update only about every 2 s, so 10 Hz samples repeat.

## Packet (version 1, node_id 4, 53 bytes)
Header (13 bytes), then 10 × speed (float, m/s).

## Done
Compiles; the logger already decodes it. A bench check on the real board is the researchers' step: still cups near 0, a fan gives a speed, `LIVE` agrees with `airflow_live`.
