// SCT-013-030 current sensor bring-up check: bias level, AC swing, RMS current.
// Plan: documents/plans/2026-12-09_sct013_check_firmware.md
// Wiring: experiment/current_node_schematic.svg
//
// Board: ESP32-C3 Super Mini.
// 3V3 -> R1 10k -> bias node -> R2 10k -> GND; C1 10 uF (+ to bias node, - to GND).
// CT sleeve (- terminal) -> bias node (NOT GND). CT tip (+ terminal) -> R3 1k -> GPIO1.
// Serial: 115200. If nothing prints, set Tools > USB CDC On Boot > Enabled.
//
// Two modes, chosen by sending one character:
//   l  live:   one line every 100 ms until you send x (Serial Monitor/Plotter).
//   r  record: 100 windows (10 s) stored, then printed at once and ended with
//              "END". Copy the output from the Serial Monitor.
// The sketch starts in live mode after the 5 s settling time.
//
// I_rms_A is raw: rms_mV / 1000 * 30 (30 A per 1 V). I_cal_A is corrected (see
// the calibration block) and cal_in_range is 0 where it is extrapolated.
// Mains voltage load: clamp only one insulated conductor, never a bare live wire.

constexpr uint8_t CT_PIN = 1;               // ADC1_CH1 (pin still to be confirmed)

constexpr float AMPS_PER_VOLT = 30.0f;      // SCT-013-030: 30 A = 1 V RMS
constexpr uint32_t SAMPLE_US = 1000;        // 1 kHz
constexpr int WINDOW_SAMPLES = 100;         // 100 ms = 6 cycles at 60 Hz
constexpr int RECORD_WINDOWS = 100;         // 10 s
constexpr uint32_t SETTLE_MS = 5000;        // C1 charging after power-up

// ---------------- CALIBRATION: corrected = a + b * raw ----------------
// 2026-12-15, against a CM-6156 clamp meter (10 turns):
//   calibration/sct013/calibration_20261215/sct013_equation_20261215.csv
// Fitted only for raw 4.28-6.88 A (reference 4.0-6.6 A). The measured no-load
// noise floor is 1.10 A, so small raw values are noise, not current.
constexpr float CT_CAL_A = -0.208003f;
constexpr float CT_CAL_B = 0.989223f;
constexpr float CT_CAL_RAW_MIN = 4.28f;
constexpr float CT_CAL_RAW_MAX = 6.88f;
// ----------------------------------------------------------------------

constexpr uint32_t CLIP_HIGH_MV = 2450;     // 11 dB range ends near 2.5 V
constexpr uint32_t CLIP_LOW_MV = 100;
constexpr uint32_t BIAS_LOW_MV = 1500;
constexpr uint32_t BIAS_HIGH_MV = 1800;

struct Window {
  uint16_t meanMv, minMv, maxMv;
  float rmsMv;
  bool clipped, badBias;
};

Window rec[RECORD_WINDOWS];
uint32_t nextUs;                            // fixed 1 ms sampling schedule

// Reads one 100 ms window: 100 samples at 1 kHz, mean removed before the RMS.
Window measureWindow() {
  uint16_t buf[WINDOW_SAMPLES];
  uint32_t sum = 0, lo = UINT32_MAX, hi = 0;
  for (int i = 0; i < WINDOW_SAMPLES; i++) {
    while ((int32_t)(micros() - nextUs) < 0) { }
    nextUs += SAMPLE_US;
    const uint32_t mv = analogReadMilliVolts(CT_PIN);
    buf[i] = mv;
    sum += mv;
    if (mv < lo) lo = mv;
    if (mv > hi) hi = mv;
  }
  const float mean = sum / (float)WINDOW_SAMPLES;
  float sq = 0;
  for (int i = 0; i < WINDOW_SAMPLES; i++) {
    const float d = buf[i] - mean;
    sq += d * d;
  }
  Window w;
  w.meanMv = (uint16_t)(mean + 0.5f);
  w.minMv = lo;
  w.maxMv = hi;
  w.rmsMv = sqrtf(sq / WINDOW_SAMPLES);
  w.clipped = hi > CLIP_HIGH_MV || lo < CLIP_LOW_MV;
  w.badBias = w.meanMv < BIAS_LOW_MV || w.meanMv > BIAS_HIGH_MV;
  return w;
}

void printRow(const Window& w) {
  const float raw = w.rmsMv / 1000.0f * AMPS_PER_VOLT;
  const int inRange = raw >= CT_CAL_RAW_MIN && raw <= CT_CAL_RAW_MAX;
  Serial.printf("%u,%u,%u,%.1f,%.3f,%.3f,%d", w.meanMv, w.minMv, w.maxMv,
                w.rmsMv, raw, CT_CAL_A + CT_CAL_B * raw, inRange);
}

void live() {
  Serial.println(F("LIVE (send x to stop)"));
  Serial.println(F("mean_mV,min_mV,max_mV,rms_mV,I_rms_A,I_cal_A,cal_in_range"));
  while (Serial.available()) Serial.read();
  nextUs = micros();
  while (true) {
    const Window w = measureWindow();
    printRow(w);
    if (w.clipped) Serial.print(F(" CLIP"));
    if (w.badBias) Serial.print(F(" BIAS?"));
    Serial.println();
    if (Serial.available() && Serial.read() == 'x') break;
  }
  Serial.println(F("Stopped. Send l for live or r to record."));
}

// Windows are stored and printed at the end so serial output does not disturb
// the sampling schedule.
void record() {
  Serial.println(F("RECORDING (10 s)..."));
  while (Serial.available()) Serial.read();
  bool clipped = false, badBias = false;
  nextUs = micros();
  for (int i = 0; i < RECORD_WINDOWS; i++) {
    rec[i] = measureWindow();
    if (rec[i].clipped) clipped = true;
    if (rec[i].badBias) badBias = true;
  }
  Serial.println(F("t_ms,mean_mV,min_mV,max_mV,rms_mV,I_rms_A,I_cal_A,cal_in_range"));
  for (int i = 0; i < RECORD_WINDOWS; i++) {
    Serial.printf("%d,", i * 100);
    printRow(rec[i]);
    Serial.println();
  }
  Serial.println(F("END"));
  if (clipped) Serial.println(F("WARNING CLIP: signal reached the ADC limits, the RMS is too low"));
  if (badBias) Serial.println(F("WARNING BIAS?: mean outside 1500-1800 mV, check R1, R2, C1 and the sleeve wire"));
  Serial.println(F("Send l for live or r to record."));
}

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  analogReadResolution(12);
  analogSetPinAttenuation(CT_PIN, ADC_11db);

  Serial.println(F("SETTLING (5 s)"));
  delay(SETTLE_MS);
  Serial.println(F("SCT-013 check (GPIO1). l = live, r = record."));
  live();
}

void loop() {
  if (!Serial.available()) return;
  const char c = Serial.read();
  if (c == 'l') live();
  else if (c == 'r') record();
}
