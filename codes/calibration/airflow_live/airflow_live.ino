// ZTS-3000-FSJT-V05 anemometer live view: prints speed and voltage continuously.
// For saving 100 samples to CSV, use airflow_check instead.
// Wiring: experiment/airflow_node_schematic.svg
//
// Board: ESP32-C3 Super Mini.
// Sensor signal -> 10k -> GPIO3 -> 10k -> GND. Sensor on its own 12 V supply,
// grounds joined. NEVER connect 12 V to the ESP32-C3.
// Serial Monitor or Serial Plotter: 115200, USB CDC On Boot > Enabled.
//
// Readings are uncorrected. Still cups read about 0.07 m/s.

constexpr uint8_t SIGNAL_PIN = 3;           // ADC1

constexpr float DIVIDER_RATIO = 2.0f;       // two equal resistors
constexpr float MS_PER_SENSOR_V = 6.0f;     // 0-30 m/s over 0-5 V
constexpr float PIN_MAX_V = 2.6f;           // 2.5 V expected at full scale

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
  Serial.printf("speed_m_s:%.2f,sensor_V:%.3f\n",
                sensorV * MS_PER_SENSOR_V, sensorV);
  if (pinV > PIN_MAX_V) {
    Serial.println(F("WARNING: pin above 2.6 V, disconnect and check the divider"));
  }
}
