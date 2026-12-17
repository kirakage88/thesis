// MPU6500 bring-up check (firmware 1 of 2).
// The module on hand is an MPU6500 (WHO_AM_I 0x70), driven by the Adafruit MPU6050 library.
// Plans: documents/plans/2026-12-07_mpu6050_check_firmware.md, 2026-12-08_mpu6500_filter.md
//
// Board: ESP32-C3 Super Mini. SDA = GPIO8, SCL = GPIO9, AD0 -> GND (0x68).
// Serial monitor: 115200. If nothing prints, set Tools > USB CDC On Boot > Enabled.
//
// Range and filter MUST match mpu6050_offset and the data-collection firmware.
// Prints raw ax,ay,az,|a| and then the corrected cx,cy,cz. The verdict uses raw.

#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <math.h>

constexpr uint8_t SDA_PIN = 8;
constexpr uint8_t SCL_PIN = 9;
constexpr uint8_t MPU_ADDR = 0x68;

constexpr mpu6050_accel_range_t ACCEL_RANGE = MPU6050_RANGE_4_G;
constexpr uint8_t REG_WHO_AM_I = 0x75;
constexpr uint8_t MPU6500_ID = 0x70;
constexpr uint8_t REG_ACCEL_CONFIG2 = 0x1D;
constexpr uint8_t ACCEL_DLPF_41HZ = 0x03;

constexpr uint32_t PERIOD_MS = 10;   // 100 Hz
constexpr int WINDOW = 100;          // one verdict per second
constexpr float G = 9.80665f;
constexpr float MAG_TOL = 1.5f;  // m/s^2 around G while still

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

uint8_t readReg(uint8_t reg) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom(MPU_ADDR, (uint8_t)1);
  return Wire.read();
}

// The MPU6500 filters the accelerometer through ACCEL_CONFIG2, which the
// Adafruit MPU6050 library does not set. Returns false if it did not take.
bool setAccelFilter() {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(REG_ACCEL_CONFIG2);
  Wire.write(ACCEL_DLPF_41HZ);
  if (Wire.endTransmission() != 0) return false;
  uint8_t got = readReg(REG_ACCEL_CONFIG2);
  Serial.printf("ACCEL_CONFIG2 = 0x%02X\n", got);
  return got == ACCEL_DLPF_41HZ;
}

float buf[WINDOW][3];
int count = 0;

void i2cScan() {
  Serial.println(F("I2C scan (0x08-0x77):"));
  int found = 0;
  for (uint8_t addr = 0x08; addr <= 0x77; addr++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) {
      Serial.print(F("  device at 0x"));
      Serial.println(addr, HEX);
      found++;
    }
  }
  if (found == 0) {
    Serial.println(F("  nothing answered: check VCC (3V3), GND, SDA/SCL wiring"));
  } else {
    Serial.println(F("  0x69 means AD0 is high; 0x68 is expected"));
  }
}

void printVerdict() {
  float mean[3] = { 0, 0, 0 };
  bool anyNan = false, allZero = true;
  bool stuck[3] = { true, true, true };

  for (int i = 0; i < WINDOW; i++) {
    for (int a = 0; a < 3; a++) {
      float v = buf[i][a];
      if (isnan(v)) anyNan = true;
      if (v != 0.0f) allZero = false;
      if (v != buf[0][a]) stuck[a] = false;
      mean[a] += v;
    }
  }
  for (int a = 0; a < 3; a++) mean[a] /= WINDOW;
  float mag = sqrtf(mean[0] * mean[0] + mean[1] * mean[1] + mean[2] * mean[2]);

  const char *verdict = "OK";
  if (anyNan || allZero) verdict = "NO DATA";
  else if (stuck[0] || stuck[1] || stuck[2]) verdict = "STUCK";
  else if (fabsf(mag - G) > MAG_TOL) verdict = "IMPLAUSIBLE (still board expected near 9.81)";

  Serial.printf("MEAN  ax=%.3f ay=%.3f az=%.3f |a|=%.3f  -> %s\n",
                mean[0], mean[1], mean[2], mag, verdict);
  Serial.printf("MEAN  corrected cx=%.3f cy=%.3f cz=%.3f\n",
                SIGN_X * mean[0] - AX_OFFSET, SIGN_Y * mean[1] - AY_OFFSET,
                mean[2] - AZ_OFFSET);
}

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  Serial.println(F("MPU6500 check"));
  Wire.begin(SDA_PIN, SCL_PIN);

  if (!mpu.begin(MPU_ADDR, &Wire)) {
    Serial.println(F("SENSOR NOT FOUND"));
    while (true) {
      i2cScan();
      Serial.printf("WHO_AM_I = 0x%02X\n", readReg(REG_WHO_AM_I));
      delay(3000);
    }
  }

  mpu.setAccelerometerRange(ACCEL_RANGE);
  uint8_t id = readReg(REG_WHO_AM_I);
  if (id != MPU6500_ID || !setAccelFilter()) {
    while (true) {
      Serial.printf("STOPPED: need an MPU6500 with the filter set (WHO_AM_I = 0x%02X)\n", id);
      delay(3000);
    }
  }

  Serial.println(F("MPU6500 detected at 0x68. Range +/-4 g, filter 41 Hz."));
  Serial.println(F("Tilt the board: the axis pointing up should read about +9.8 m/s^2."));
  Serial.println(F("ax,ay,az,|a|,cx,cy,cz  (m/s^2; c = corrected)"));
}

void loop() {
  static uint32_t next = millis();
  if ((int32_t)(millis() - next) < 0) return;
  next += PERIOD_MS;

  sensors_event_t a, g, temp;
  mpu.getEvent(&a, &g, &temp);

  float ax = a.acceleration.x, ay = a.acceleration.y, az = a.acceleration.z;
  float mag = sqrtf(ax * ax + ay * ay + az * az);
  Serial.printf("%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f\n", ax, ay, az, mag,
                SIGN_X * ax - AX_OFFSET, SIGN_Y * ay - AY_OFFSET, az - AZ_OFFSET);

  buf[count][0] = ax;
  buf[count][1] = ay;
  buf[count][2] = az;
  if (++count == WINDOW) {
    count = 0;
    printVerdict();
  }
}
