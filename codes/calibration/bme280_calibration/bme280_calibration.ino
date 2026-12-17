// BME280 temperature and humidity calibration on the ambient node.
// Procedure: proposal draft, Section 3.1.9.2
// Plan:      documents/plans/2026-12-14_bme280_calibration.md
//
// Board: ESP32-C3 Super Mini. BME280 at 0x76, SDA = GPIO8, SCL = GPIO9.
// Reference: indoor thermo-hygrometer.
// Serial Monitor: 115200 baud, line ending "Newline", Tools > USB CDC On Boot > Enabled.
//
// Three levels, 30 paired readings each, 10-15 s apart:
//   L1: Air-conditioned room     L2: Classroom     L3: Open-air canteen
//
// Serial commands:
//   L1 L2 L3   Choose the level. Any order.
//   <T> <RH>   Reference temperature (C) and humidity (%), e.g.  24.6 55
//              The BME280 is read at that moment and stored with them.
//   m          Live readings on/off (use it to wait until the node settles).
//   u          Undo the most recent reading.
//   clear      Erase the chosen level.
//   p          Print all stored readings as CSV.
//   s          Show progress.
//   c          Fit ref = a + b * raw for temperature and humidity.
//   reset      Erase everything.
//
// Readings are saved in flash, so they survive a restart or a move between
// locations. Only 'reset' (or 'clear', 'u') removes them.

#include <Wire.h>
#include <WiFi.h>
#include <Preferences.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>
#include <math.h>

constexpr uint8_t SDA_PIN = 8;
constexpr uint8_t SCL_PIN = 9;
constexpr uint8_t BME_ADDR = 0x76;

constexpr int N_LEVELS = 3;
constexpr int N_PAIRS = 30;
constexpr int CHANNELS = 2;  // 0 = temperature, 1 = humidity

// Provisional acceptance criteria (Section 3.1.9.2).
constexpr float TOLERANCE[CHANNELS] = { 0.5f, 3.0f };    // corrected error limit
constexpr float MAX_SD_DIFF[CHANNELS] = { 0.3f, 2.0f };  // SD of (BME280 - reference)
constexpr float MIN_SPAN[CHANNELS] = { 5.0f, 15.0f };    // between lowest and highest level
constexpr float PASS_FRACTION = 0.95f;

constexpr uint32_t LIVE_PERIOD_MS = 2000;

const char *LEVEL_NAME[N_LEVELS] = { "Conditioned room", "Classroom", "Open-air canteen" };
const char *CHANNEL_NAME[CHANNELS] = { "TEMPERATURE", "HUMIDITY" };
const char *UNIT[CHANNELS] = { "C", "%RH" };

struct Store {
  uint32_t magic;
  int count[N_LEVELS];
  float ref[CHANNELS][N_LEVELS][N_PAIRS];
  float raw[CHANNELS][N_LEVELS][N_PAIRS];
};
constexpr uint32_t MAGIC = 0xB2800001;

Store data;
Preferences prefs;
Adafruit_BME280 bme;
bool bmeReady = false;
bool live = false;
int currentLevel = -1;
int lastLevel = -1;
uint32_t lastRecordMs = 0;

void clearAll() {
  memset(&data, 0, sizeof(data));
  data.magic = MAGIC;
}

void save() {
  if (prefs.putBytes("store", &data, sizeof(data)) != sizeof(data)) {
    Serial.println(F("WARNING: could not save to flash. Copy the Serial output now."));
  }
}

void load() {
  if (prefs.getBytesLength("store") != sizeof(data)
      || prefs.getBytes("store", &data, sizeof(data)) != sizeof(data)
      || data.magic != MAGIC) {
    clearAll();
  }
}

bool readBme(float value[CHANNELS]) {
  Wire.beginTransmission(BME_ADDR);
  if (Wire.endTransmission() != 0) {
    bmeReady = false;
  } else if (!bmeReady) {
    bmeReady = bme.begin(BME_ADDR, &Wire);
    if (bmeReady) delay(100);
  }
  if (bmeReady) {
    value[0] = bme.readTemperature();
    value[1] = bme.readHumidity();
    if (!isnan(value[0]) && !isnan(value[1])) return true;
  }
  Serial.println(F("BME280: NO DATA (check wiring, address 0x76)."));
  return false;
}

void printStatus() {
  Serial.println();
  Serial.println(F("=== LEVELS ==="));
  bool allFull = true;
  for (int l = 0; l < N_LEVELS; l++) {
    Serial.printf("  %s L%d  %-17s %2d / %d%s\n", (l == currentLevel) ? "->" : "  ", l + 1,
                  LEVEL_NAME[l], data.count[l], N_PAIRS, (data.count[l] == N_PAIRS) ? "  done" : "");
    if (data.count[l] < N_PAIRS) allFull = false;
  }
  if (allFull) {
    Serial.println(F("All three levels complete. Send 'c'."));
  } else if (currentLevel < 0) {
    Serial.println(F("Choose a level: type L1, L2 or L3."));
  } else if (data.count[currentLevel] < N_PAIRS) {
    Serial.printf("Selected L%d %s. Type the reference T and RH for pair #%d (e.g. 24.6 55).\n",
                  currentLevel + 1, LEVEL_NAME[currentLevel], data.count[currentLevel] + 1);
  } else {
    Serial.println(F("This level is full. Choose another level: L1, L2 or L3."));
  }
}

void printRows() {
  Serial.println(F("level,reading,ref_T_C,raw_T_C,ref_RH,raw_RH"));
  for (int l = 0; l < N_LEVELS; l++) {
    for (int i = 0; i < data.count[l]; i++) {
      Serial.printf("%d,%d,%.2f,%.3f,%.2f,%.3f\n", l + 1, i + 1,
                    data.ref[0][l][i], data.raw[0][l][i], data.ref[1][l][i], data.raw[1][l][i]);
    }
  }
}

void recordPair(const float ref[CHANNELS]) {
  if (currentLevel < 0 || data.count[currentLevel] >= N_PAIRS) {
    Serial.println(F("Reading NOT stored."));
    printStatus();
    return;
  }
  if (lastRecordMs > 0 && millis() - lastRecordMs < 10000) {
    Serial.println(F("NOTE: less than 10 s since the last reading."));
  }

  float raw[CHANNELS];
  if (!readBme(raw)) {
    Serial.println(F("Reading NOT stored."));
    return;
  }

  int l = currentLevel;
  int i = data.count[l]++;
  for (int c = 0; c < CHANNELS; c++) {
    data.ref[c][l][i] = ref[c];
    data.raw[c][l][i] = raw[c];
  }
  lastLevel = l;
  lastRecordMs = millis();
  save();

  if (i == 0) Serial.println(F("level,reading,ref_T_C,raw_T_C,ref_RH,raw_RH"));
  Serial.printf("%d,%d,%.2f,%.3f,%.2f,%.3f\n", l + 1, i + 1, ref[0], raw[0], ref[1], raw[1]);

  if (fabsf(raw[0] - ref[0]) > 5.0f || fabsf(raw[1] - ref[1]) > 20.0f) {
    Serial.println(F("WARNING: large difference. Check the values you typed ('u' to undo)."));
  }
  if (data.count[l] == N_PAIRS) {
    Serial.printf("\nL%d %s complete.\n", l + 1, LEVEL_NAME[l]);
    printStatus();
  }
}

void computeCalibration() {
  for (int l = 0; l < N_LEVELS; l++) {
    if (data.count[l] < 2) {
      Serial.println(F("Need readings at all three levels before fitting."));
      printStatus();
      return;
    }
  }
  bool full = data.count[0] == N_PAIRS && data.count[1] == N_PAIRS && data.count[2] == N_PAIRS;
  float a[CHANNELS], b[CHANNELS];

  for (int c = 0; c < CHANNELS; c++) {
    // Ordinary least squares on all paired readings of this channel.
    double sx = 0, sy = 0;
    int n = 0;
    for (int l = 0; l < N_LEVELS; l++) {
      for (int i = 0; i < data.count[l]; i++) {
        sx += data.raw[c][l][i];
        sy += data.ref[c][l][i];
        n++;
      }
    }
    double mx = sx / n, my = sy / n, sxx = 0, syy = 0, sxy = 0;
    for (int l = 0; l < N_LEVELS; l++) {
      for (int i = 0; i < data.count[l]; i++) {
        double dx = data.raw[c][l][i] - mx;
        double dy = data.ref[c][l][i] - my;
        sxx += dx * dx;
        syy += dy * dy;
        sxy += dx * dy;
      }
    }
    if (sxx < 1e-9 || syy < 1e-9) {
      Serial.printf("%s: readings do not change between levels; cannot fit.\n", CHANNEL_NAME[c]);
      return;
    }
    b[c] = sxy / sxx;
    a[c] = my - (sxy / sxx) * mx;
    double r2 = (sxy * sxy) / (sxx * syy);

    Serial.printf("\n=== %s (%s) ===\n", CHANNEL_NAME[c], UNIT[c]);
    Serial.println(F("level,reading,ref,raw,raw_abs_err,corrected,corr_abs_err,within_tol"));
    bool accuracyOk = true, repeatOk = true;
    float meanErr[N_LEVELS], maeRaw[N_LEVELS], maeCorr[N_LEVELS], sdDiff[N_LEVELS], passPct[N_LEVELS];
    float low = 1e9f, high = -1e9f;

    for (int l = 0; l < N_LEVELS; l++) {
      int m = data.count[l];
      double sumRef = 0, sumDiff = 0, sumAbsRaw = 0, sumAbsCorr = 0;
      int passed = 0;
      for (int i = 0; i < m; i++) {
        float ref = data.ref[c][l][i];
        float raw = data.raw[c][l][i];
        float corr = a[c] + b[c] * raw;
        bool ok = fabsf(corr - ref) <= TOLERANCE[c];
        if (ok) passed++;
        sumRef += ref;
        sumDiff += raw - ref;
        sumAbsRaw += fabsf(raw - ref);
        sumAbsCorr += fabsf(corr - ref);
        Serial.printf("%d,%d,%.2f,%.3f,%.3f,%.3f,%.3f,%s\n", l + 1, i + 1, ref, raw,
                      fabsf(raw - ref), corr, fabsf(corr - ref), ok ? "PASS" : "FAIL");
      }
      double meanDiff = sumDiff / m, sq = 0;
      for (int i = 0; i < m; i++) {
        double d = (data.raw[c][l][i] - data.ref[c][l][i]) - meanDiff;
        sq += d * d;
      }
      float meanRef = sumRef / m;
      low = fminf(low, meanRef);
      high = fmaxf(high, meanRef);
      meanErr[l] = meanDiff;
      maeRaw[l] = sumAbsRaw / m;
      maeCorr[l] = sumAbsCorr / m;
      sdDiff[l] = sqrt(sq / (m - 1));
      passPct[l] = 100.0f * passed / m;
      if ((float)passed / m < PASS_FRACTION) accuracyOk = false;
      if (sdDiff[l] > MAX_SD_DIFF[c]) repeatOk = false;
    }

    Serial.println(F("level,n,mean_error,raw_MAE,corr_MAE,SD_of_diff,within_tol_pct"));
    for (int l = 0; l < N_LEVELS; l++) {
      Serial.printf("%d,%d,%.3f,%.3f,%.3f,%.3f,%.1f\n", l + 1, data.count[l],
                    meanErr[l], maeRaw[l], maeCorr[l], sdDiff[l], passPct[l]);
    }
    Serial.printf("Fit: ref = %.6f + %.6f * raw   (R^2 = %.6f, n = %d)\n", a[c], b[c], r2, n);
    if (high - low < MIN_SPAN[c]) {
      Serial.printf("WARNING: levels differ by only %.1f %s (need %.0f). Repeat the session.\n",
                    high - low, UNIT[c], MIN_SPAN[c]);
    }
    Serial.printf("Accuracy (within +/-%.1f %s for >= 95%% per level): %s\n",
                  TOLERANCE[c], UNIT[c], accuracyOk ? "PASS" : "FAIL");
    Serial.printf("Repeatability (SD of difference <= %.1f %s per level): %s\n",
                  MAX_SD_DIFF[c], UNIT[c], repeatOk ? "PASS" : "FAIL");
    Serial.printf("%s: %s\n", CHANNEL_NAME[c],
                  !full ? "INCOMPLETE (need 30 pairs per level)"
                        : (accuracyOk && repeatOk && high - low >= MIN_SPAN[c]) ? "PASS" : "FAIL");
  }

  Serial.println(F("\nPaste-ready constants:"));
  Serial.printf("constexpr float BME_TEMP_A = %.6ff, BME_TEMP_B = %.6ff;\n", a[0], b[0]);
  Serial.printf("constexpr float BME_HUM_A = %.6ff, BME_HUM_B = %.6ff;\n", a[1], b[1]);
}

// Accepts "24.6 55" or "24.6,55".
bool parseReference(String cmd, float ref[CHANNELS]) {
  cmd.replace(',', ' ');
  const char *s = cmd.c_str();
  char *end = nullptr;
  ref[0] = strtof(s, &end);
  if (end == s) return false;
  const char *second = end;
  ref[1] = strtof(second, &end);
  if (end == second || *end != '\0') return false;
  return ref[0] >= 0.0f && ref[0] <= 60.0f && ref[1] >= 5.0f && ref[1] <= 100.0f;
}

void handleCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  float ref[CHANNELS];
  if (cmd == "m") {
    live = !live;
    Serial.println(live ? F("Live readings ON (send 'm' to stop).") : F("Live readings OFF."));
  } else if (cmd == "s") {
    printStatus();
  } else if (cmd == "p") {
    printRows();
  } else if (cmd == "c") {
    live = false;
    computeCalibration();
  } else if (cmd == "u") {
    if (lastLevel >= 0 && data.count[lastLevel] > 0) {
      currentLevel = lastLevel;
      data.count[currentLevel]--;
      save();
      Serial.println(F("Removed the last reading."));
    } else {
      Serial.println(F("Nothing to undo since the last restart (use 'clear' to redo a level)."));
    }
    printStatus();
  } else if (cmd == "clear") {
    if (currentLevel >= 0) {
      data.count[currentLevel] = 0;
      save();
      Serial.printf("Cleared %s.\n", LEVEL_NAME[currentLevel]);
    }
    printStatus();
  } else if (cmd == "reset") {
    clearAll();
    save();
    currentLevel = -1;
    lastLevel = -1;
    Serial.println(F("All readings erased."));
    printStatus();
  } else if (cmd.length() == 2 && (cmd[0] == 'L' || cmd[0] == 'l') && cmd[1] >= '1' && cmd[1] <= '3') {
    currentLevel = cmd[1] - '1';
    lastRecordMs = 0;
    printStatus();
  } else if (parseReference(cmd, ref)) {
    recordPair(ref);
  } else {
    Serial.println(F("Unknown command. L1/L2/L3, reference 'T RH' (e.g. 24.6 55), m, u, clear, p, s, c, reset"));
  }
}

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  // Radio on, so the node warms itself as it will in the field.
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);

  Wire.begin(SDA_PIN, SCL_PIN);
  prefs.begin("bmecal", false);
  load();

  Serial.println();
  Serial.println(F("BME280 calibration (temperature and humidity)"));
  Serial.println(F("Commands: L1 L2 L3 | <T> <RH> | m | u | clear | p | s | c | reset"));
  printStatus();
}

void loop() {
  if (Serial.available()) handleCommand(Serial.readStringUntil('\n'));

  static uint32_t nextLive = 0;
  if (live && (int32_t)(millis() - nextLive) >= 0) {
    nextLive = millis() + LIVE_PERIOD_MS;
    float v[CHANNELS];
    if (readBme(v)) Serial.printf("live  T = %.2f C  RH = %.2f %%\n", v[0], v[1]);
  }
}
