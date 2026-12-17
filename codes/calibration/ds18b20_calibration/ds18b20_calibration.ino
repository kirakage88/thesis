// DS18B20 three-probe calibration on the ambient node.
// Procedure: proposal draft, Section 3.1.9.1
// Plan:      documents/plans/2026-12-14_ds18b20_calibration.md
//
// Board: ESP32-C3 Super Mini. DS18B20 data = GPIO10 with a 4.7k pull-up to 3V3.
// Reference: RS PRO RS52 thermometer (type K probe).
// Serial Monitor: 115200 baud, line ending "Newline", Tools > USB CDC On Boot > Enabled.
//
// Three levels, 30 paired readings each, 10-15 s apart:
//   Level 1: Ice bath        Level 2: Room-temperature water        Level 3: Hot water
//
// Choose a level first (1, 2 or 3 below), then record its readings.
//
// Serial commands:
//   L1 L2 L3   Choose Level 1 (ice), 2 (normal) or 3 (hot). Any order.
//   <number>   Read the RS52, type its value in C (e.g. 0.3) and press Enter.
//              All three probes are read and stored with that reference.
//   m          Live readings on/off (use it to wait for the bath to settle).
//   u          Undo the most recent reading.
//   clear      Erase the chosen level.
//   s          Show progress.
//   c          Fit T_ref = a + b * T_raw for each probe and print the results.
//   reset      Erase everything.
//
// Data is kept in RAM only. Copy the Serial Monitor output to a file before
// unplugging the node.

#include <OneWire.h>
#include <DallasTemperature.h>
#include <math.h>

constexpr uint8_t ONE_WIRE_PIN = 10;
constexpr int PROBES = 3;
constexpr int N_LEVELS = 3;
constexpr int N_PAIRS = 30;

// Provisional acceptance criteria (Section 3.1.9.1).
constexpr float TOLERANCE_C = 1.0f;       // corrected error limit (RS52 accuracy)
constexpr float PASS_FRACTION = 0.95f;    // share of readings within the limit, per level
constexpr float MAX_SD_DIFF_C = 0.2f;     // SD of (raw - reference), per level

constexpr uint32_t LIVE_PERIOD_MS = 2000;

const char PROBE_NAME[PROBES] = { 'A', 'B', 'C' };
DeviceAddress probeAddr[PROBES] = {
  { 0x28, 0xD9, 0x36, 0x87, 0x00, 0xD5, 0x4E, 0xF5 },
  { 0x28, 0x67, 0xCC, 0x87, 0x00, 0x0A, 0x7B, 0x3B },
  { 0x28, 0x2A, 0x70, 0x87, 0x00, 0x09, 0x59, 0xA0 },
};
const char *LEVEL_NAME[N_LEVELS] = { "Level 1 (Ice)", "Level 2 (Normal)", "Level 3 (Hot)" };

OneWire oneWire(ONE_WIRE_PIN);
DallasTemperature probes(&oneWire);

float refData[N_LEVELS][N_PAIRS];
float rawData[PROBES][N_LEVELS][N_PAIRS];
int pairCount[N_LEVELS] = { 0, 0, 0 };
int currentLevel = -1;         // -1 until the user chooses a level
int lastLevel = -1;            // level of the most recent reading, for 'u'
uint32_t lastRecordMs = 0;
bool live = false;

// Reads all three probes. Returns false if any of them gave no usable value.
bool readProbes(float t[PROBES]) {
  probes.requestTemperatures();  // blocks about 750 ms at 12-bit
  bool ok = true;
  for (int p = 0; p < PROBES; p++) {
    t[p] = probes.getTempC(probeAddr[p]);
    if (t[p] == DEVICE_DISCONNECTED_C) {
      Serial.printf("Probe %c: NO DATA (check wiring and address).\n", PROBE_NAME[p]);
      ok = false;
    } else if (t[p] == 85.0f) {
      Serial.printf("Probe %c: 85 C power-on value (check power).\n", PROBE_NAME[p]);
      ok = false;
    }
  }
  return ok;
}

void printStatus() {
  Serial.println();
  Serial.println(F("=== LEVELS ==="));
  for (int l = 0; l < N_LEVELS; l++) {
    Serial.printf("  %s L%d  %-17s %2d / %d%s\n", (l == currentLevel) ? "->" : "  ", l + 1,
                  LEVEL_NAME[l], pairCount[l], N_PAIRS,
                  (pairCount[l] == N_PAIRS) ? "  done" : "");
  }
  if (currentLevel < 0) {
    Serial.println(F("Choose a level: type L1, L2 or L3."));
  } else if (pairCount[currentLevel] < N_PAIRS) {
    Serial.printf("Selected %s. Type the RS52 reading for pair #%d.\n",
                  LEVEL_NAME[currentLevel], pairCount[currentLevel] + 1);
  } else if (pairCount[0] == N_PAIRS && pairCount[1] == N_PAIRS && pairCount[2] == N_PAIRS) {
    Serial.println(F("All three levels complete. Send 'c'."));
  } else {
    Serial.println(F("This level is full. Choose another level: L1, L2 or L3."));
  }
}

void recordPair(float ref) {
  if (currentLevel < 0 || pairCount[currentLevel] >= N_PAIRS) {
    Serial.println(F("Reading NOT stored."));
    printStatus();
    return;
  }
  if (pairCount[currentLevel] > 0 && lastRecordMs > 0 && millis() - lastRecordMs < 10000) {
    Serial.println(F("NOTE: less than 10 s since the last reading."));
  }

  float t[PROBES];
  if (!readProbes(t)) {
    Serial.println(F("Reading NOT stored."));
    return;
  }

  int l = currentLevel;
  int i = pairCount[l]++;
  refData[l][i] = ref;
  for (int p = 0; p < PROBES; p++) rawData[p][l][i] = t[p];
  lastLevel = l;
  lastRecordMs = millis();

  if (i == 0) Serial.println(F("level,reading,ref_C,A_raw_C,B_raw_C,C_raw_C"));
  Serial.printf("%d,%d,%.2f,%.4f,%.4f,%.4f\n", l + 1, i + 1, ref, t[0], t[1], t[2]);

  for (int p = 0; p < PROBES; p++) {
    if (fabsf(t[p] - ref) > 5.0f) {
      Serial.printf("WARNING: probe %c differs from the reference by more than 5 C. "
                    "Check the value you typed ('u' to undo).\n", PROBE_NAME[p]);
    }
  }

  if (pairCount[l] == N_PAIRS) {
    Serial.printf("\n%s complete.\n", LEVEL_NAME[l]);
    printStatus();
  }
}

void computeCalibration() {
  for (int l = 0; l < N_LEVELS; l++) {
    if (pairCount[l] < 2) {
      Serial.println(F("Need readings at all three levels before fitting."));
      printStatus();
      return;
    }
  }
  bool full = pairCount[0] == N_PAIRS && pairCount[1] == N_PAIRS && pairCount[2] == N_PAIRS;

  float a[PROBES], b[PROBES];

  for (int p = 0; p < PROBES; p++) {
    // Ordinary least squares on all paired readings of this probe.
    double sx = 0, sy = 0;
    int n = 0;
    for (int l = 0; l < N_LEVELS; l++) {
      for (int i = 0; i < pairCount[l]; i++) {
        sx += rawData[p][l][i];
        sy += refData[l][i];
        n++;
      }
    }
    double mx = sx / n, my = sy / n, sxx = 0, syy = 0, sxy = 0;
    for (int l = 0; l < N_LEVELS; l++) {
      for (int i = 0; i < pairCount[l]; i++) {
        double dx = rawData[p][l][i] - mx;
        double dy = refData[l][i] - my;
        sxx += dx * dx;
        syy += dy * dy;
        sxy += dx * dy;
      }
    }
    if (sxx < 1e-9 || syy < 1e-9) {
      Serial.printf("Probe %c: readings do not change between levels; cannot fit.\n", PROBE_NAME[p]);
      return;
    }
    b[p] = sxy / sxx;
    a[p] = my - (sxy / sxx) * mx;
    double r2 = (sxy * sxy) / (sxx * syy);

    Serial.printf("\n=== PROBE %c ===\n", PROBE_NAME[p]);
    Serial.println(F("level,reading,ref_C,raw_C,raw_abs_err_C,corrected_C,corr_abs_err_C,within_tol"));
    bool accuracyOk = true, repeatOk = true;
    float maeRaw[N_LEVELS], maeCorr[N_LEVELS], sdDiff[N_LEVELS], passPct[N_LEVELS];
    float meanRef[N_LEVELS], meanRaw[N_LEVELS];

    for (int l = 0; l < N_LEVELS; l++) {
      int m = pairCount[l];
      double sumRef = 0, sumRaw = 0, sumAbsRaw = 0, sumAbsCorr = 0, sumDiff = 0;
      int passed = 0;
      for (int i = 0; i < m; i++) {
        float ref = refData[l][i];
        float raw = rawData[p][l][i];
        float corr = a[p] + b[p] * raw;
        bool ok = fabsf(corr - ref) <= TOLERANCE_C;
        if (ok) passed++;
        sumRef += ref;
        sumRaw += raw;
        sumDiff += raw - ref;
        sumAbsRaw += fabsf(raw - ref);
        sumAbsCorr += fabsf(corr - ref);
        Serial.printf("%d,%d,%.2f,%.4f,%.4f,%.4f,%.4f,%s\n", l + 1, i + 1, ref, raw,
                      fabsf(raw - ref), corr, fabsf(corr - ref), ok ? "PASS" : "FAIL");
      }
      double meanDiff = sumDiff / m, sq = 0;
      for (int i = 0; i < m; i++) {
        double d = (rawData[p][l][i] - refData[l][i]) - meanDiff;
        sq += d * d;
      }
      meanRef[l] = sumRef / m;
      meanRaw[l] = sumRaw / m;
      maeRaw[l] = sumAbsRaw / m;
      maeCorr[l] = sumAbsCorr / m;
      sdDiff[l] = sqrt(sq / (m - 1));
      passPct[l] = 100.0f * passed / m;
      if ((float)passed / m < PASS_FRACTION) accuracyOk = false;
      if (sdDiff[l] > MAX_SD_DIFF_C) repeatOk = false;
    }

    Serial.println(F("level,n,mean_ref_C,mean_raw_C,raw_MAE_C,corr_MAE_C,SD_raw_minus_ref_C,within_tol_pct"));
    for (int l = 0; l < N_LEVELS; l++) {
      Serial.printf("%d,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.1f\n", l + 1, pairCount[l],
                    meanRef[l], meanRaw[l], maeRaw[l], maeCorr[l], sdDiff[l], passPct[l]);
    }
    Serial.printf("Fit: T_ref = %.6f + %.6f * T_raw   (R^2 = %.6f, n = %d)\n", a[p], b[p], r2, n);
    Serial.printf("Accuracy (within +/-%.1f C for >= 95%% per level): %s\n",
                  TOLERANCE_C, accuracyOk ? "PASS" : "FAIL");
    Serial.printf("Repeatability (SD of raw - ref <= %.2f C per level): %s\n",
                  MAX_SD_DIFF_C, repeatOk ? "PASS" : "FAIL");
    Serial.printf("Probe %c: %s\n", PROBE_NAME[p],
                  !full ? "INCOMPLETE (need 30 pairs per level)"
                        : (accuracyOk && repeatOk) ? "PASS" : "FAIL");
  }

  Serial.println(F("\nPaste-ready constants (order A, B, C):"));
  Serial.printf("constexpr float PROBE_A_COEF[3] = { %.6ff, %.6ff, %.6ff };  // intercept a\n", a[0], a[1], a[2]);
  Serial.printf("constexpr float PROBE_B_COEF[3] = { %.6ff, %.6ff, %.6ff };  // slope b\n", b[0], b[1], b[2]);
}

void handleCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  if (cmd == "m") {
    live = !live;
    Serial.println(live ? F("Live readings ON (send 'm' to stop).") : F("Live readings OFF."));
  } else if (cmd == "s") {
    printStatus();
  } else if (cmd == "c") {
    live = false;
    computeCalibration();
  } else if (cmd == "u") {
    if (lastLevel >= 0 && pairCount[lastLevel] > 0) {
      currentLevel = lastLevel;
      pairCount[currentLevel]--;
      Serial.println(F("Removed the last reading."));
    } else {
      Serial.println(F("Nothing to undo."));
    }
    printStatus();
  } else if (cmd == "clear") {
    if (currentLevel < 0) {
      printStatus();
      return;
    }
    pairCount[currentLevel] = 0;
    Serial.printf("Cleared %s.\n", LEVEL_NAME[currentLevel]);
    printStatus();
  } else if (cmd == "reset") {
    for (int l = 0; l < N_LEVELS; l++) pairCount[l] = 0;
    currentLevel = -1;
    lastLevel = -1;
    Serial.println(F("All readings cleared."));
    printStatus();
  } else if (cmd.length() == 2 && (cmd[0] == 'L' || cmd[0] == 'l') && cmd[1] >= '1' && cmd[1] <= '3') {
    currentLevel = cmd[1] - '1';
    lastRecordMs = 0;
    printStatus();
  } else {
    char *end = nullptr;
    float ref = strtof(cmd.c_str(), &end);
    if (end == cmd.c_str() || *end != '\0' || isnan(ref) || ref < -10.0f || ref > 90.0f) {
      Serial.println(F("Unknown command. Choose L1/L2/L3, type the RS52 reading, or: m, u, clear, s, c, reset"));
      return;
    }
    recordPair(ref);
  }
}

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  probes.begin();
  probes.setResolution(12);

  Serial.println();
  Serial.println(F("DS18B20 calibration (probes A, B, C) against the RS PRO RS52"));
  Serial.println(F("Commands: L1 L2 L3 | <ref_C> | m (live) | u | clear | s | c | reset"));
  printStatus();
}

void loop() {
  if (Serial.available()) handleCommand(Serial.readStringUntil('\n'));

  static uint32_t nextLive = 0;
  if (live && (int32_t)(millis() - nextLive) >= 0) {
    nextLive = millis() + LIVE_PERIOD_MS;
    float t[PROBES];
    if (readProbes(t)) {
      Serial.printf("live  A = %.2f  B = %.2f  C = %.2f\n", t[0], t[1], t[2]);
    }
  }
}
