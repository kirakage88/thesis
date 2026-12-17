// Ambient node bring-up check: BME280 (temperature, humidity) + three DS18B20.
// Board: ESP32-C3 Super Mini. SDA = GPIO8, SCL = GPIO9, DS18B20 data = GPIO10
// with a 4.7k pull-up to 3V3. Serial 115200; set Tools > USB CDC On Boot > Enabled.
//
// Prints one reading of every sensor each 2 s with a verdict per sensor:
//   OK           value present and in a believable indoor range
//   NO DATA      sensor not answering
//   RESET (85 C) DS18B20 power-on value: conversion did not run (check power)
//   IMPLAUSIBLE  value outside the believable range
//
// Each line shows the raw value and the corrected value (cal = a + b * raw, see
// the calibration block below). Verdicts are judged on the raw value.
// Run ambient_address_check first if a probe shows NO DATA.
// To find which physical probe is A, B or C, warm one in your hand and watch
// which column rises.

#include <Wire.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>
#include <math.h>

constexpr uint8_t SDA_PIN = 8;
constexpr uint8_t SCL_PIN = 9;
constexpr uint8_t ONE_WIRE_PIN = 10;
constexpr uint8_t BME_ADDR = 0x76;
constexpr uint32_t PERIOD_MS = 2000;  // a 12-bit DS18B20 conversion takes 750 ms

// ---------------- CALIBRATION: corrected = a + b * raw ----------------
// DS18B20, 2026-12-14, against RS PRO RS52:
//   calibration/ds18b20/calibration_20261214/ds18b20_equations_20261214.csv
//   Fitted over raw -0.6 to 62 C. CHECK THE RS52 AT 0 C before relying on these:
//   it read 1.2-1.4 C in the ice bath.
// BME280, 2026-12-15, classroom folder:
//   calibration/bme280/calibration_20261215_classroom/bme280_equations_20261215.csv
//   Fitted over about 26-33 C and 38-70 %RH (reference), with the Wi-Fi radio on.
constexpr float PROBE_CAL_A[3] = { 1.802734f, 1.865450f, 1.933318f };  // A, B, C
constexpr float PROBE_CAL_B[3] = { 0.977266f, 0.986412f, 0.969733f };
constexpr float BME_T_A = 1.342853f, BME_T_B = 0.956362f;
constexpr float BME_RH_A = 5.390156f, BME_RH_B = 1.063711f;
// ----------------------------------------------------------------------

constexpr float TEMP_MIN = 0.0f, TEMP_MAX = 60.0f;  // coil can get near 0 C
constexpr float HUM_MIN = 10.0f, HUM_MAX = 99.9f;

constexpr int PROBES = 3;
const char PROBE_NAME[PROBES] = { 'A', 'B', 'C' };
DeviceAddress probeAddr[PROBES] = {
  { 0x28, 0xD9, 0x36, 0x87, 0x00, 0xD5, 0x4E, 0xF5 },
  { 0x28, 0x67, 0xCC, 0x87, 0x00, 0x0A, 0x7B, 0x3B },
  { 0x28, 0x2A, 0x70, 0x87, 0x00, 0x09, 0x59, 0xA0 },
};

OneWire oneWire(ONE_WIRE_PIN);
DallasTemperature probes(&oneWire);
Adafruit_BME280 bme;
bool bmeReady = false;

bool bmeAnswers() {
  Wire.beginTransmission(BME_ADDR);
  return Wire.endTransmission() == 0;
}

const char *tempVerdict(float t) {
  if (isnan(t)) return "NO DATA";
  if (t < TEMP_MIN || t > TEMP_MAX) return "IMPLAUSIBLE";
  return "OK";
}

const char *probeVerdict(float t) {
  if (t == DEVICE_DISCONNECTED_C) return "NO DATA";
  if (t == 85.0f) return "RESET (85 C)";
  return tempVerdict(t);
}

void readBme() {
  // Re-initialise if it was missing or dropped off the bus.
  if (!bmeAnswers()) bmeReady = false;
  else if (!bmeReady) {
    bmeReady = bme.begin(BME_ADDR, &Wire);
    if (bmeReady) delay(100);  // first conversion
  }

  if (!bmeReady) {
    Serial.println("BME280   NO DATA (nothing usable at 0x76)");
    return;
  }

  float t = bme.readTemperature();
  float h = bme.readHumidity();
  const char *hv = isnan(h) ? "NO DATA" : (h < HUM_MIN || h > HUM_MAX) ? "IMPLAUSIBLE" : "OK";
  Serial.printf("BME280   T  raw %6.2f  cal %6.2f C   %s\n",
                t, BME_T_A + BME_T_B * t, tempVerdict(t));
  Serial.printf("BME280   RH raw %6.2f  cal %6.2f %%   %s\n",
                h, BME_RH_A + BME_RH_B * h, hv);
}

void readProbes() {
  probes.requestTemperatures();  // blocks until the conversion is done
  for (int i = 0; i < PROBES; i++) {
    float t = probes.getTempC(probeAddr[i]);
    // No correction for a missing probe or the 85 C power-on value.
    const bool valid = t != DEVICE_DISCONNECTED_C && t != 85.0f;
    const float cal = valid ? PROBE_CAL_A[i] + PROBE_CAL_B[i] * t : NAN;
    Serial.printf("Probe %c  T  raw %7.2f  cal %6.2f C  %s\n",
                  PROBE_NAME[i], t, cal, probeVerdict(t));
  }
}

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  Wire.begin(SDA_PIN, SCL_PIN);
  probes.begin();
  probes.setResolution(12);

  Serial.println();
  Serial.println("Ambient node check (raw and calibrated values)");
}

void loop() {
  static uint32_t next = millis();
  if ((int32_t)(millis() - next) < 0) return;
  next = millis() + PERIOD_MS;

  Serial.printf("--- t = %lu s ---\n", millis() / 1000);
  readBme();
  readProbes();
}
