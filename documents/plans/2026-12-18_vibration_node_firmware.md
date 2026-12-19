# Plan: vibration node firmware (2026-12-18)

Second real node sketch, same structure as `ambient_node`. Builds on `2026-12-18_ambient_node_firmware.md`, `2026-12-08_mpu6500_filter.md`, `2026-12-09_mpu6050_orientation_revision.md`; where they differ, this wins.

## Files
- `codes/experiment/vibration_node/vibration_node.ino` and `espnow_proto.h` (identical copy).
- Libraries: the vendored `codes/experiment/libraries/Adafruit_MPU6050` (accepts the MPU6500, `WHO_AM_I` 0x70), Unified Sensor, BusIO.

## Behaviour
- Board: ESP32-C3 Super Mini. MPU6500 at 0x68 (SDA GPIO8, SCL GPIO9, AD0 to GND).
- **Same settings as the offset calibration**, so its offsets stay valid: ±4 g (8192 counts per g), accelerometer low-pass `ACCEL_CONFIG2` (0x1D) = 0x03 (about 41 Hz), set up through the Adafruit library as in `mpu6050_offset`.
- On START: 6,000 readings at 100 Hz on a fixed 10 ms timer; reading k at START + k × 10 ms (reading 0 at START); 25 readings per packet, 240 packets, then stop. The worst timer lateness is printed at the end (`DONE` line).
- **Raw counts, int16, no offset removed.** Only the frame change of the offset procedure is applied: the chip's X and Y are multiplied by −1 (the paper's frame: +X up, +Z outward, +Y front). The laptop subtracts the offsets later.
- ESP-NOW, START, START reply, ABORT, echo/status, resend: exactly as the ambient node. `flags` bit 0 = an I2C read failed in this packet (the previous reading is repeated).
- Live view: latest ax, ay, az in counts.

## Packet (version 1, node_id 3, 163 bytes)
Header (13 bytes), then 25 × (ax, ay, az) as little-endian int16.

## Done
Compiles; the logger decodes the format (already in place). A bench check on the real board (X about +8192 counts at rest in the correct mounting, filter register reads 0x03) and the T4s vibration test are the researchers' step.
