// Board check: blinks the onboard LED and prints once per blink.
// Board: ESP32-C3 Super Mini. Onboard LED = GPIO8, lights when the pin is LOW.
// Serial monitor: 115200. Tools > USB CDC On Boot > Enabled, or nothing prints.
//
// GPIO8 is also SDA on the vibration node, so no I2C is used here.

constexpr uint8_t LED_PIN = 8;
constexpr uint32_t HALF_PERIOD_MS = 15;

uint32_t blinkCount = 0;

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
}

void loop() {
  digitalWrite(LED_PIN, LOW);  // on
  Serial.printf("blink %lu, uptime %lu ms\n", (unsigned long)++blinkCount, (unsigned long)millis());
  delay(HALF_PERIOD_MS);
  digitalWrite(LED_PIN, HIGH);  // off
  delay(HALF_PERIOD_MS);
}
