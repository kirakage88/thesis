// ZTS-3000-FSJT-V05 anemometer bring-up check: captures voltage and airspeed.
// Plan: documents/plans/2026-12-09_airflow_check_firmware.md
// Wiring: experiment/airflow_node_schematic.svg
//
// Board: ESP32-C3 Super Mini.
// Sensor signal -> 10k -> GPIO3 -> 10k -> GND. Sensor on its own 12 V supply,
// grounds joined. NEVER connect 12 V to the ESP32-C3.
// Serial: 115200. If nothing prints, set Tools > USB CDC On Boot > Enabled.
//
// Send 's' to capture 100 samples at 10 Hz (10 s). The output ends with "END".
// Save it to CSV with capture_airflow.ps1 (close the Serial Monitor first).
//
// Readings are uncorrected. Below the starting speed (0.4 to 0.8 m/s) the cups
// may not turn, so a reading near zero does not mean the air is still.

constexpr uint8_t SIGNAL_PIN = 3;           // ADC1

constexpr float DIVIDER_RATIO = 2.0f;       // two equal resistors
constexpr float MS_PER_SENSOR_V = 6.0f;     // 0-30 m/s over 0-5 V
constexpr float PIN_MAX_V = 2.6f;           // 2.5 V expected at full scale

constexpr uint32_t SAMPLE_MS = 5;
constexpr int READS_PER_SAMPLE = 20;        // one sample every 100 ms (10 Hz)
constexpr int CAPTURE_SAMPLES = 100;

// One sample is the mean of 20 readings. pin_min_V and pin_max_V are the lowest
// and highest of those 20, to show how noisy the signal is inside each sample.
void capture() {
  Serial.println(F("t_ms,pin_V,pin_min_V,pin_max_V,sensor_V,speed_m_s"));
  bool overVoltage = false;
  const uint32_t start = millis();
  uint32_t next = start;

  for (int i = 0; i < CAPTURE_SAMPLES; i++) {
    const uint32_t tMs = next - start;
    uint32_t sumMv = 0, minMv = UINT32_MAX, maxMv = 0;

    for (int j = 0; j < READS_PER_SAMPLE; j++) {
      while ((int32_t)(millis() - next) < 0) delay(1);
      next += SAMPLE_MS;
      const uint32_t mv = analogReadMilliVolts(SIGNAL_PIN);
      sumMv += mv;
      if (mv < minMv) minMv = mv;
      if (mv > maxMv) maxMv = mv;
    }

    const float pinV = (sumMv / (float)READS_PER_SAMPLE) / 1000.0f;
    const float sensorV = pinV * DIVIDER_RATIO;
    Serial.printf("%lu,%.3f,%.3f,%.3f,%.3f,%.2f\n", (unsigned long)tMs, pinV,
                  minMv / 1000.0f, maxMv / 1000.0f, sensorV,
                  sensorV * MS_PER_SENSOR_V);
    if (maxMv / 1000.0f > PIN_MAX_V) overVoltage = true;
  }

  Serial.println(F("END"));
  if (overVoltage) {
    Serial.println(F("WARNING: pin above 2.6 V, disconnect and check the divider"));
  }
}

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  analogReadResolution(12);
  analogSetPinAttenuation(SIGNAL_PIN, ADC_11db);

  Serial.println(F("Airflow sensor check (GPIO3). Send s to capture."));
}

void loop() {
  if (Serial.available() && Serial.read() == 's') capture();
}
