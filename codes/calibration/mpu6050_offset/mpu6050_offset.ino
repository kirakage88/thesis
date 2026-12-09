// MPU6500 offset correction (firmware 2 of 2).
// The module on hand is an MPU6500 (WHO_AM_I 0x70), driven by the Adafruit MPU6050 library.
// Plans: documents/plans/2026-12-07_mpu6050_offset_firmware.md, 2026-12-08_mpu6500_filter.md
// Procedure: "Offset Correction Procedure for the MPU6050 Accelerometer" in the proposal draft.
//
// Orientation (the paper's frame): sensor against a rigid vertical surface, +X up,
// +Z outward, +Y to the front. As mounted, the chip's own X and Y arrows point the opposite
// way (they read negative), so the sketch multiplies X and Y by -1 right after reading
// (SIGN_X, SIGN_Y). Everything printed and every offset is in the paper's frame:
// gravity reads about +9.81 m/s^2 on X.
// Target after correction: X = 0, Y = 0, Z = 0. Gravity is removed together with the X offset.
// The same sign flip must be used in the data-collection firmware.

// Board: ESP32-C3 Super Mini. SDA = GPIO8, SCL = GPIO9, AD0 -> GND (0x68).
// Serial monitor: 115200, line ending "Newline". If nothing prints, set USB CDC On Boot > Enabled.
//
// Commands:  skip = end warm-up early (bench use only)   r = record "before"
//            c = apply offsets and record "after"          a = abort / back to waiting
//
// Range and filter MUST match mpu6050_check and the data-collection firmware.
// Offsets are kept in RAM only. Copy the printed constants block.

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

constexpr int N_SAMPLES = 200;
constexpr uint32_t SAMPLE_PERIOD_US = 10000;  // 100 Hz
constexpr uint32_t WARMUP_S = 300;

const float EXPECTED[3] = {0.0f, 0.0f, 0.0f};  // target after correction
constexpr float SIGN_X = -1.0f;  // chip X reads opposite to the paper's +X
constexpr float SIGN_Y = -1.0f;  // chip Y reads opposite to the paper's +Y
const char AXIS_NAME[3] = {'X', 'Y', 'Z'};

Adafruit_MPU6050 mpu;

// Declared before the first function so Arduino's generated prototypes can see it.
struct Stats {
  float mean[3];
  float sd[3];
  float meanDtUs;
  float maxDevUs;
};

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

enum State { WARMUP, WAITING };
State state = WARMUP;
uint32_t warmupStartMs = 0;
uint32_t lastCountdownMs = 0;
bool warmupSkipped = false;

bool haveOffsets = false;
float offset[3] = {0, 0, 0};
float beforeMean[3] = {0, 0, 0};

// Records N_SAMPLES at 100 Hz and prints raw CSV rows. Returns false if aborted.
bool record(const char *stage, Stats &out) {
  double sum[3] = {0, 0, 0}, sumsq[3] = {0, 0, 0};
  uint32_t prev = 0;
  double dtSum = 0;
  float maxDev = 0;

  uint32_t next = micros() + SAMPLE_PERIOD_US;
  for (int i = 0; i < N_SAMPLES; i++) {
    while ((int32_t)(micros() - next) < 0) {
      if (Serial.available() && Serial.peek() == 'a') {
        Serial.readStringUntil('\n');
        Serial.println(F("Aborted."));
        return false;
      }
    }
    uint32_t t = micros();
    next += SAMPLE_PERIOD_US;

    sensors_event_t a, g, temp;
    mpu.getEvent(&a, &g, &temp);
    float v[3] = {SIGN_X * a.acceleration.x, SIGN_Y * a.acceleration.y, a.acceleration.z};

    for (int k = 0; k < 3; k++) {
      sum[k] += v[k];
      sumsq[k] += (double)v[k] * v[k];
    }
    if (i > 0) {
      float dt = (float)(t - prev);
      dtSum += dt;
      float dev = fabsf(dt - (float)SAMPLE_PERIOD_US);
      if (dev > maxDev) maxDev = dev;
    }
    prev = t;
    Serial.printf("%s,%d,%lu,%.6f,%.6f,%.6f\n", stage, i, (unsigned long)t, v[0], v[1], v[2]);
  }

  for (int k = 0; k < 3; k++) {
    double m = sum[k] / N_SAMPLES;
    double var = sumsq[k] / N_SAMPLES - m * m;
    out.mean[k] = (float)m;
    out.sd[k] = var > 0 ? (float)sqrt(var) : 0.0f;
  }
  out.meanDtUs = (float)(dtSum / (N_SAMPLES - 1));
  out.maxDevUs = maxDev;
  return true;
}

void printTiming(const Stats &s) {
  Serial.printf("Timing: mean interval %.1f us (target %lu), max deviation %.1f us\n",
                s.meanDtUs, (unsigned long)SAMPLE_PERIOD_US, s.maxDevUs);
}

void doBefore() {
  Serial.println(F("Recording BEFORE (keep the sensor still)..."));
  Serial.println(F("stage,i,t_us,ax_raw,ay_raw,az_raw"));
  Stats s;
  if (!record("before", s)) return;

  for (int k = 0; k < 3; k++) {
    beforeMean[k] = s.mean[k];
    offset[k] = s.mean[k] - EXPECTED[k];
  }
  haveOffsets = true;

  Serial.println();
  Serial.println(F("=== BEFORE (m/s^2) ==="));
  Serial.println(F("axis,expected,mean_before,sd,offset"));
  for (int k = 0; k < 3; k++) {
    Serial.printf("%c,%.6f,%.6f,%.6f,%.6f\n", AXIS_NAME[k], EXPECTED[k], s.mean[k], s.sd[k], offset[k]);
  }
  printTiming(s);
  if (warmupSkipped) Serial.println(F("NOTE: warm-up was skipped; do not use these offsets for the thesis."));
  if (fabsf(s.mean[1]) > 3.0f || fabsf(s.mean[2]) > 3.0f || s.mean[0] < 7.0f) {
    Serial.println(F("WARNING: sensor is probably not in the +X-up orientation (+Z out, +Y front); X should read about +9.81 after the sign flip."));
  }

  Serial.println();
  Serial.println(F("Paste-ready constants (AX_OFFSET includes gravity, about +9.81):"));
  Serial.printf("const float AX_OFFSET = %.6f;\n", offset[0]);
  Serial.printf("const float AY_OFFSET = %.6f;\n", offset[1]);
  Serial.printf("const float AZ_OFFSET = %.6f;\n", offset[2]);
  Serial.println(F("Corrected reading = raw - OFFSET. Send 'c' to check."));
}

void doAfter() {
  if (!haveOffsets) {
    Serial.println(F("No offsets yet. Send 'r' first."));
    return;
  }
  Serial.println(F("Recording AFTER (same position, offsets applied)..."));
  Serial.println(F("stage,i,t_us,ax_raw,ay_raw,az_raw"));
  Stats s;
  if (!record("after", s)) return;

  Serial.println();
  Serial.println(F("=== CHECK, Table 3.19 (m/s^2) ==="));
  Serial.println(F("axis,expected,mean_before,offset,mean_after_corrected,residual"));
  for (int k = 0; k < 3; k++) {
    float corrected = s.mean[k] - offset[k];
    Serial.printf("%c,%.6f,%.6f,%.6f,%.6f,%.6f\n", AXIS_NAME[k], EXPECTED[k], beforeMean[k],
                  offset[k], corrected, corrected - EXPECTED[k]);
  }
  printTiming(s);
  Serial.println(F("This only confirms the offsets were applied; it is not independent validation."));
}

void handleCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  if (cmd == "skip") {
    if (state == WARMUP) {
      state = WAITING;
      warmupSkipped = true;
      Serial.println(F("Warm-up skipped. Send 'r' to record BEFORE."));
    }
    return;
  }
  if (state == WARMUP) {
    Serial.println(F("Still warming up (send 'skip' to end early for bench tests)."));
    return;
  }
  if (cmd == "r") doBefore();
  else if (cmd == "c") doAfter();
  else if (cmd == "a") Serial.println(F("Ready. Send 'r' to record BEFORE."));
  else Serial.println(F("Unknown command. Use: r, c, a, skip"));
}

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  Serial.println(F("MPU6500 offset correction"));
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

  Serial.println(F("Range +/-4 g, filter 41 Hz, 100 Hz sampling."));
  Serial.println(F("Mount: vertical surface, +X up, +Z outward, +Y to the front (chip X/Y read negative; flipped in code). Do not touch it."));
  Serial.printf("Warm-up: %lu s.\n", (unsigned long)WARMUP_S);
  warmupStartMs = millis();
  lastCountdownMs = warmupStartMs;
}

void loop() {
  if (state == WARMUP) {
    uint32_t elapsed = (millis() - warmupStartMs) / 1000;
    if (elapsed >= WARMUP_S) {
      state = WAITING;
      Serial.println(F("Warm-up done. Send 'r' to record BEFORE."));
    } else if (millis() - lastCountdownMs >= 30000) {
      lastCountdownMs = millis();
      Serial.printf("Warm-up: %lu s left\n", (unsigned long)(WARMUP_S - elapsed));
    }
  }

  if (Serial.available()) {
    handleCommand(Serial.readStringUntil('\n'));
  }
}
