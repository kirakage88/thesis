// ZTS-3000-FSJT-V05 anemometer live view: prints speed and voltage continuously.
// For saving 100 samples to CSV, use airflow_check instead.
// Wiring: experiment/airflow_node_schematic.svg
//
// Board: ESP32-C3 Super Mini.
// Sensor signal -> 10k -> GPIO3 -> 10k -> GND. Sensor on its own 12 V supply,
// grounds joined. NEVER connect 12 V to the ESP32-C3.
// Serial Monitor or Serial Plotter: 115200, USB CDC On Boot > Enabled.
//
// speed_m_s is raw (still cups read about 0.07 m/s); speed_cal_m_s is corrected
// (see the calibration block) and cal_in_range is 0 where it is extrapolated.

constexpr uint8_t SIGNAL_PIN = 3;           // ADC1

constexpr float DIVIDER_RATIO = 2.0f;       // two equal resistors
constexpr float MS_PER_SENSOR_V = 6.0f;     // 0-30 m/s over 0-5 V
constexpr float PIN_MAX_V = 2.6f;           // 2.5 V expected at full scale

// ---------------- CALIBRATION: corrected = a + b * raw ----------------
// 2026-12-11, calibration/airflow/calibration_20261211/
//   airflow_calibration_20261211_results.md  (V_ref = 0.514 + 0.540 * V_raw)
// PROVISIONAL: this run FAILED its Table C pass check (R^2 = 0.47).
// Fitted only for raw 3.33-6.42 m/s; outside that the corrected value is an
// extrapolation (still cups, raw 0.07, would show about 0.55 m/s).
constexpr float AIR_CAL_A = 0.514f;
constexpr float AIR_CAL_B = 0.540f;
constexpr float AIR_CAL_RAW_MIN = 3.33f;
constexpr float AIR_CAL_RAW_MAX = 6.42f;
// ----------------------------------------------------------------------

constexpr uint32_t SAMPLE_MS = 5;
constexpr int SAMPLES = 20;                 // one line every 100 ms (10 Hz)

uint32_t sumMv = 0;
int count = 0;
uint32_t next = 0;

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  analogReadResolution(12);
  analogSetPinAttenuation(SIGNAL_PIN, ADC_11db);
  next = millis();
}

void loop() {
  if ((int32_t)(millis() - next) < 0) return;
  next += SAMPLE_MS;

  sumMv += analogReadMilliVolts(SIGNAL_PIN);
  if (++count < SAMPLES) return;

  const float pinV = (sumMv / (float)SAMPLES) / 1000.0f;
  const float sensorV = pinV * DIVIDER_RATIO;
  sumMv = 0;
  count = 0;

  // "name:value" pairs are labelled lines in the Serial Plotter.
  const float raw = sensorV * MS_PER_SENSOR_V;
  const int inRange = raw >= AIR_CAL_RAW_MIN && raw <= AIR_CAL_RAW_MAX;
  Serial.printf("speed_m_s:%.2f,speed_cal_m_s:%.2f,sensor_V:%.3f,cal_in_range:%d\n",
                raw, AIR_CAL_A + AIR_CAL_B * raw, sensorV, inRange);
  if (pinV > PIN_MAX_V) {
    Serial.println(F("WARNING: pin above 2.6 V, disconnect and check the divider"));
  }
}
