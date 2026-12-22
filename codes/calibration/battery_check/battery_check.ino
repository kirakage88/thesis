// Battery check: reads a single 18650 through a 100k/100k divider and prints voltage, percent and a verdict.
// Board: ESP32-C3 Super Mini. Serial monitor: 115200. Tools > USB CDC On Boot > Enabled.
//
// Wiring: TP4056 B+ -> 100k -> GPIO3 -> 100k -> GND, 100 nF to 10 uF from GPIO3 to GND
// (electrolytic: + to GPIO3; with 10 uF wait about 5 s before trusting the reading).
// GPIO3 is ADC1, so it keeps working when the Wi-Fi/ESP-NOW radio is on.
// Optional: TP4056 CHRG pad -> GPIO0, STDBY pad -> GPIO1 (set USE_STATUS_PINS to 1).
//   Both are open-drain and go LOW when active. The pins use the internal pull-up.
//
// Read the percent with the charger unplugged: while charging the voltage reads high.
// Multimeter calibration: type the measured battery voltage (for example 3.97) and press Enter.

#define USE_STATUS_PINS 0

constexpr uint8_t BAT_PIN = 3;
constexpr uint8_t CHRG_PIN = 0;
constexpr uint8_t STDBY_PIN = 1;

constexpr float DIVIDER_RATIO = 2.0;  // (100k + 100k) / 100k
constexpr uint8_t SAMPLES = 32;
constexpr uint32_t PRINT_MS = 2000;
constexpr float READY_V = 4.10;  // about 93 %
constexpr float LOW_V = 3.50;

float calFactor = 1.0;  // multiplier found with a multimeter; hardcode it once known

const float CURVE_V[] = {3.30, 3.50, 3.60, 3.70, 3.80, 3.90, 4.00, 4.10, 4.20};
const int CURVE_P[] = {0, 5, 15, 35, 55, 70, 82, 93, 100};
constexpr int CURVE_N = sizeof(CURVE_V) / sizeof(CURVE_V[0]);

float readBatteryV() {
  uint32_t mv = 0;
  for (uint8_t i = 0; i < SAMPLES; i++) {
    mv += analogReadMilliVolts(BAT_PIN);
    delay(2);
  }
  return (mv / (float)SAMPLES) * DIVIDER_RATIO * calFactor / 1000.0;
}

int batteryPercent(float v) {
  if (v <= CURVE_V[0]) return 0;
  if (v >= CURVE_V[CURVE_N - 1]) return 100;
  for (int i = 1; i < CURVE_N; i++) {
    if (v < CURVE_V[i]) {
      return CURVE_P[i - 1] + (CURVE_P[i] - CURVE_P[i - 1]) * (v - CURVE_V[i - 1]) / (CURVE_V[i] - CURVE_V[i - 1]);
    }
  }
  return 100;
}

void setup() {
  Serial.begin(115200);
  analogSetPinAttenuation(BAT_PIN, ADC_11db);
#if USE_STATUS_PINS
  pinMode(CHRG_PIN, INPUT_PULLUP);
  pinMode(STDBY_PIN, INPUT_PULLUP);
#endif
  Serial.println("Battery check. Type the multimeter voltage to calibrate.");
}

void loop() {
  static uint32_t lastPrint = 0;

  if (Serial.available()) {
    float measured = Serial.parseFloat();
    while (Serial.available()) Serial.read();
    if (measured > 2.5 && measured < 4.5) {
      float raw = readBatteryV() / calFactor;
      calFactor = measured / raw;
      Serial.printf("calFactor = %.4f (set float calFactor to this value)\n", calFactor);
    }
  }

  if (millis() - lastPrint < PRINT_MS) return;
  lastPrint = millis();

  float v = readBatteryV();
  const char* verdict = v >= READY_V ? "READY" : (v < LOW_V ? "LOW - charge" : "CHARGE");

#if USE_STATUS_PINS
  bool charging = digitalRead(CHRG_PIN) == LOW;
  bool full = digitalRead(STDBY_PIN) == LOW;
  const char* charger = charging ? "CHARGING" : (full ? "FULL" : "no charger");
  Serial.printf("%.3f V  %3d %%  %s  charger: %s\n", v, batteryPercent(v), verdict, charger);
#else
  Serial.printf("%.3f V  %3d %%  %s\n", v, batteryPercent(v), verdict);
#endif
}
