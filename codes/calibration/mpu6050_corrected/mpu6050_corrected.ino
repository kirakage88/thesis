// MPU6500 with the calibration applied (sign flip + offsets), 100 Hz.
// Offsets from the 2026-12-09 run: calibration/mpu6050/mpu6050_offset_before_20261209.csv,
// _after_ and _check_ files. Orientation: +X up, +Z outward, +Y front (paper frame).
// Use: live check that a still sensor reads about 0 on all axes, and the base for the
// vibration-node firmware (same range, filter, sign flip and offsets).
//
// Board: ESP32-C3 Super Mini. SDA = GPIO8, SCL = GPIO9, AD0 -> GND (0x68).
// Serial monitor / plotter: 115200. Needs the Adafruit_MPU6050 copy in codes/calibration/libraries/.
// Output: t_us,ax,ay,az (corrected),ax_raw,ay_raw,az_raw (chip values, before the
// sign flip and offsets), m/s^2, one row every 10 ms.
// Commands: p = pause/resume printing.
//
// Range and filter MUST match mpu6050_check and mpu6050_offset; changing either means
// re-running mpu6050_offset and replacing the offsets below.

#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>

constexpr uint8_t SDA_PIN = 8;
constexpr uint8_t SCL_PIN = 9;
constexpr uint8_t MPU_ADDR = 0x68;

constexpr mpu6050_accel_range_t ACCEL_RANGE = MPU6050_RANGE_4_G;
constexpr uint8_t REG_WHO_AM_I = 0x75;
constexpr uint8_t MPU6500_ID = 0x70;
constexpr uint8_t REG_ACCEL_CONFIG2 = 0x1D;
constexpr uint8_t ACCEL_DLPF_41HZ = 0x03;

constexpr uint32_t SAMPLE_PERIOD_US = 10000;  // 100 Hz

// ---------------- CALIBRATION: corrected = sign * raw - offset --------
// 2026-12-09 offset run, 200 samples at 100 Hz:
//   calibration/mpu6050/mpu6050_offset_before_summary_20261209.csv
// Orientation: +X up, +Z outward, +Y front. Chip X and Y read negative as
// mounted. The X offset includes gravity, so corrected values are about 0 only
// when the board is still in that orientation. Offset only, no scale correction.
constexpr float SIGN_X = -1.0f;
constexpr float SIGN_Y = -1.0f;
constexpr float AX_OFFSET = 9.647741f;
constexpr float AY_OFFSET = 0.078620f;
constexpr float AZ_OFFSET = 0.043850f;
// ----------------------------------------------------------------------

Adafruit_MPU6050 mpu;
bool paused = false;
uint32_t nextUs = 0;

uint8_t readReg(uint8_t reg) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom(MPU_ADDR, (uint8_t)1);
  return Wire.read();
}

bool setAccelFilter() {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(REG_ACCEL_CONFIG2);
  Wire.write(ACCEL_DLPF_41HZ);
  if (Wire.endTransmission() != 0) return false;
  return readReg(REG_ACCEL_CONFIG2) == ACCEL_DLPF_41HZ;
}

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(400000);

  if (!mpu.begin(MPU_ADDR, &Wire)) {
    Serial.println(F("SENSOR NOT FOUND. Run mpu6050_check first."));
    while (true) yield();
  }
  mpu.setAccelerometerRange(ACCEL_RANGE);
  if (readReg(REG_WHO_AM_I) != MPU6500_ID || !setAccelFilter()) {
    Serial.println(F("STOPPED: need an MPU6500 with the filter set. Run mpu6050_check."));
    while (true) yield();
  }

  Serial.println(F("MPU6500 corrected: +/-4 g, 41 Hz filter, 100 Hz, offsets applied."));
  Serial.println(F("Let it warm up 5 min for the same conditions as the calibration."));
  Serial.println(F("t_us,ax,ay,az,ax_raw,ay_raw,az_raw"));
  nextUs = micros() + SAMPLE_PERIOD_US;
}

void loop() {
  if (Serial.available() && Serial.read() == 'p') paused = !paused;

  if ((int32_t)(micros() - nextUs) < 0) return;
  uint32_t t = micros();
  nextUs += SAMPLE_PERIOD_US;

  sensors_event_t a, g, temp;
  mpu.getEvent(&a, &g, &temp);
  float ax = SIGN_X * a.acceleration.x - AX_OFFSET;
  float ay = SIGN_Y * a.acceleration.y - AY_OFFSET;
  float az = a.acceleration.z - AZ_OFFSET;

  if (!paused) {
    Serial.printf("%lu,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f\n", (unsigned long)t, ax, ay, az,
                  a.acceleration.x, a.acceleration.y, a.acceleration.z);
  }
}
