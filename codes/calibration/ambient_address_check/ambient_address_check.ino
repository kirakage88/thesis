// Ambient node address checker: BME280 (I2C) + three DS18B20 (OneWire)
// Board: ESP32-C3 Super Mini. Tools > USB CDC On Boot > Enabled. Serial 115200.
//
// What it does (repeats every 5 s):
//   1. (always first) Scans the I2C bus and reports every address found; expects the BME280 at 0x76.
//      Also reads the chip ID (register 0xD0): 0x60 = BME280, 0x58 = BMP280 (no humidity).
//   2. Searches the OneWire bus and lists each DS18B20 address with a CRC check,
//      labelling the known probes A, B and C; expects exactly 3.
// Needs no calibration constants and reads no temperatures except a quick
// per-probe sanity reading.

#include <Wire.h>
#include <OneWire.h>
#include <DallasTemperature.h>

const uint8_t PIN_SDA = 8;
const uint8_t PIN_SCL = 9;
const uint8_t PIN_ONE_WIRE = 10;  // same as ONE_WIRE_BUS in ambient_module_final

// BME280 is always checked first. Set to true once the DS18B20 probes are soldered.
const bool CHECK_PROBES = true;

const uint8_t BME_EXPECTED_ADDR = 0x76;  // firmware uses 0x76; SDO high gives 0x77

// Known probes (from ambient_module_final). Change if the probes are replaced.
const uint8_t KNOWN_A[8] = { 0x28, 0xD9, 0x36, 0x87, 0x00, 0xD5, 0x4E, 0xF5 };
const uint8_t KNOWN_B[8] = { 0x28, 0x67, 0xCC, 0x87, 0x00, 0x0A, 0x7B, 0x3B };
const uint8_t KNOWN_C[8] = { 0x28, 0x2A, 0x70, 0x87, 0x00, 0x09, 0x59, 0xA0 };

OneWire oneWire(PIN_ONE_WIRE);
DallasTemperature sensors(&oneWire);

void printAddress(const uint8_t *a) {
  Serial.print("{ ");
  for (uint8_t i = 0; i < 8; i++) {
    Serial.print("0x");
    if (a[i] < 0x10) Serial.print('0');
    Serial.print(a[i], HEX);
    if (i < 7) Serial.print(", ");
  }
  Serial.print(" }");
}

const char *probeLabel(const uint8_t *a) {
  if (memcmp(a, KNOWN_A, 8) == 0) return "Probe A";
  if (memcmp(a, KNOWN_B, 8) == 0) return "Probe B";
  if (memcmp(a, KNOWN_C, 8) == 0) return "Probe C";
  return "UNKNOWN (not A/B/C)";
}

uint8_t readReg(uint8_t addr, uint8_t reg, bool &ok) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) { ok = false; return 0; }
  if (Wire.requestFrom((int)addr, 1) != 1) { ok = false; return 0; }
  ok = true;
  return Wire.read();
}

bool checkI2C() {
  Serial.println("[I2C] Scanning (SDA GPIO8, SCL GPIO9)...");
  uint8_t found = 0;
  uint8_t bmeAddr = 0;
  for (uint8_t addr = 1; addr < 127; addr++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) {
      found++;
      Serial.print("  found 0x");
      if (addr < 0x10) Serial.print('0');
      Serial.println(addr, HEX);
      if (addr == 0x76 || addr == 0x77) bmeAddr = addr;
    }
  }
  if (found == 0) Serial.println("  nothing found: check SDA/SCL wiring, power and pull-ups");

  if (bmeAddr == 0) {
    Serial.println("[I2C] FAIL: nothing at 0x76 or 0x77");
    return false;
  }
  if (bmeAddr != BME_EXPECTED_ADDR) {
    Serial.println("[I2C] WARNING: BME280 is at 0x77 but the firmware uses 0x76. SDO is floating "
                   "or high in the schematic: tie SDO to GND for 0x76.");
  }
  bool ok;
  uint8_t id = readReg(bmeAddr, 0xD0, ok);
  Serial.print("[I2C] Chip ID at 0x");
  Serial.print(bmeAddr, HEX);
  Serial.print(" = 0x");
  Serial.print(id, HEX);
  if (!ok) { Serial.println("  (read failed)"); return false; }
  if (id == 0x60) {
    Serial.println("  -> BME280 OK");
    return bmeAddr == BME_EXPECTED_ADDR;
  }
  if (id == 0x58) { Serial.println("  -> BMP280: no humidity sensor, wrong part"); return false; }
  Serial.println("  -> unexpected chip");
  return false;
}

bool checkOneWire() {
  Serial.println("[1-Wire] Searching (GPIO10)...");
  oneWire.reset_search();
  uint8_t addr[8];
  uint8_t count = 0, known = 0;
  bool crcOk = true;
  while (oneWire.search(addr)) {
    count++;
    Serial.print("  #");
    Serial.print(count);
    Serial.print(" ");
    printAddress(addr);
    bool crc = OneWire::crc8(addr, 7) == addr[7];
    bool isDS18B20 = addr[0] == 0x28;
    const char *label = probeLabel(addr);
    Serial.print("  ");
    Serial.print(label);
    if (!crc) Serial.print("  CRC BAD");
    if (!isDS18B20) Serial.print("  not a DS18B20 (family 0x28 expected)");
    if (label[0] == 'P') known++;
    crcOk = crcOk && crc;
    if (crc && isDS18B20) {
      sensors.requestTemperaturesByAddress(addr);
      Serial.print("  now ");
      Serial.print(sensors.getTempC(addr), 2);
      Serial.print(" C");
    }
    Serial.println();
  }
  Serial.print("[1-Wire] ");
  Serial.print(count);
  Serial.println(" device(s) found");
  if (count == 0) Serial.println("  nothing found: check DQ on GPIO10, 4.7k pull-up to 3V3, power");

  bool pass = (count == 3) && (known == 3) && crcOk;
  if (!pass) {
    if (count != 3) Serial.println("[1-Wire] FAIL: expected exactly 3 probes");
    else if (known != 3) Serial.println("[1-Wire] FAIL: a probe is not A, B or C; update the KNOWN_ arrays");
    else Serial.println("[1-Wire] FAIL: CRC error");
  }
  return pass;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL);
  sensors.begin();
  sensors.setResolution(12);
  Serial.println();
  Serial.println("=== Ambient node address check ===");
}

void loop() {
  bool bme = checkI2C();
  Serial.print("RESULT: BME280 ");
  Serial.print(bme ? "OK" : "FAIL");
  if (CHECK_PROBES) {
    bool ds = checkOneWire();
    Serial.print(" | DS18B20 x3 ");
    Serial.print(ds ? "OK" : "FAIL");
  } else {
    Serial.print(" | DS18B20 skipped (CHECK_PROBES = false)");
  }
  Serial.println();
  Serial.println("----------------------------------");
  delay(5000);
}
