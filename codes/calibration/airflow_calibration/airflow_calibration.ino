// ZTS-3000-FSJT-V05 airflow sensor calibration & validation firmware.
// Procedure: documents/draft/03_Chapter_3_1_10_5_Airflow_Sensor_Validation.docx (Section 3.1.10.5)
// Plan:      documents/plans/2026-12-09_airflow_calibration_firmware.md
// Wiring:    experiment/airflow_node_schematic.svg
//
// Board: ESP32-C3 Super Mini.
// Sensor signal (green) -> 10k -> GPIO3 (ADC1) -> 10k -> GND.
// Sensor powered from 12 V DC supply; grounds joined. NEVER connect 12 V to the ESP32-C3.
// Serial Monitor: 115200 baud, line ending "Newline", Tools > USB CDC On Boot > Enabled.
//
// Protocol (Table B & Section 3.1.10.5):
//   4 levels in one session, 30 paired readings per level spaced 10-15 s apart:
//     Level 0: Fan OFF (0 m/s, zero offset & noise check)
//     Level 1: JisuLife Handheld Fan 7 - Speed 1
//     Level 2: JisuLife Handheld Fan 7 - Speed 3
//     Level 3: JisuLife Handheld Fan 7 - Speed 5
//
// Serial Commands:
//   <number>   Type the handheld reference airspeed in m/s (e.g. 1.85) and press Enter
//              to sample GPIO3 (100 ms average of 20 reads) and record the pair.
//   z          Auto-record 30 no-flow readings at Level 0 spaced 10 s apart (ref = 0.00).
//              Send 'a' during auto-capture to abort. 'z force' overwrites existing Level 0 data.
//   u          Undo the most recent reading (switches back to its level if auto-advanced).
//   level <n>  Switch to or restart Level n (0, 1, 2, or 3).
//   s          Show status / counts recorded per level.
//   c          Fit linear regression (V_ref = a + b * V_raw) on Levels 1-3, print
//              Table 3.15, evaluate Table C pass/fail criteria, and print C++ constants.
//   reset      Clear all readings from RAM and start over at Level 0.

#include <Arduino.h>
#include <math.h>

constexpr uint8_t SIGNAL_PIN = 3;            // ADC1

constexpr float DIVIDER_RATIO = 2.0f;        // two 10 kOhm resistors
constexpr float MS_PER_SENSOR_V = 6.0f;      // 0-30 m/s over 0-5 V (V_raw = 12 * U_pin)
constexpr float PIN_MAX_V = 2.6f;            // 2.5 V expected at 5 V full scale
constexpr float STARTING_SPEED_MS = 0.30f;   // manufacturer starting wind speed <= 0.3 m/s

constexpr uint32_t SAMPLE_MS = 5;
constexpr int READS_PER_SAMPLE = 20;         // 100 ms window (10 Hz equivalent)

constexpr int N_LEVELS = 4;
constexpr int N_PAIRS = 30;
constexpr uint32_t LEVEL0_INTERVAL_MS = 10000; // 10 s spacing for auto zero-flow capture

// Table C provisional acceptance criteria
constexpr float ACC_REL_TOL = 0.10f;         // +/-10% of reference reading
constexpr float ACC_ABS_TOL_MS = 0.20f;      // or +/-0.2 m/s, whichever is larger
constexpr float ACC_PASS_FRACTION = 0.95f;   // at least 95% of readings at each flow level
constexpr float REPEATABILITY_MAX_PCT = 5.0f;// SD at a fixed level <= 5% of reading

const char *LEVEL_NAMES[N_LEVELS] = {
  "No flow (Fan OFF)",
  "Level 1 (Fan speed 1)",
  "Level 2 (Fan speed 3)",
  "Level 3 (Fan speed 5)"
};

// Declared before functions so Arduino's auto-generated prototypes see them.
struct SampleReading {
  float pinV;
  float sensorV;
  float rawMs;
  bool overVoltage;
};

struct LevelStats {
  float meanRef;
  float meanRaw;
  float sdRaw;
  float rsdRawPct;
  float meanSignedErrRaw;
  float maeRaw;
  float meanCorr;
  float meanSignedErrCorr;
  float maeCorr;
  int passCount;
  float passRatePct;
  bool accuracyPass;
  bool repeatabilityPass;
};

float refData[N_LEVELS][N_PAIRS];
float rawData[N_LEVELS][N_PAIRS];
float pinVData[N_LEVELS][N_PAIRS];
int pairCount[N_LEVELS] = {0, 0, 0, 0};
int currentLevel = 0;
int lastRecordedLevel = -1;                  // level of the most recent reading, for 'u'
uint32_t lastRecordMs = 0;

// First level with fewer than N_PAIRS readings, or -1 if all are complete.
int nextIncompleteLevel() {
  for (int l = 0; l < N_LEVELS; l++) {
    if (pairCount[l] < N_PAIRS) return l;
  }
  return -1;
}

// Samples 20 ADC readings spaced 5 ms apart (100 ms total), identical to airflow_check/airflow_live.
SampleReading takeSample() {
  uint32_t sumMv = 0;
  uint32_t maxMv = 0;
  uint32_t next = millis();

  for (int j = 0; j < READS_PER_SAMPLE; j++) {
    while ((int32_t)(millis() - next) < 0) delay(1);
    next += SAMPLE_MS;
    const uint32_t mv = analogReadMilliVolts(SIGNAL_PIN);
    sumMv += mv;
    if (mv > maxMv) maxMv = mv;
  }

  SampleReading r;
  r.pinV = (sumMv / (float)READS_PER_SAMPLE) / 1000.0f;
  r.sensorV = r.pinV * DIVIDER_RATIO;
  r.rawMs = r.sensorV * MS_PER_SENSOR_V;
  r.overVoltage = (maxMv / 1000.0f) > PIN_MAX_V;
  return r;
}

void printPrompt() {
  Serial.println();
  if (currentLevel < N_LEVELS) {
    Serial.printf("--- Current: %s [%d/%d recorded] ---\n",
                  LEVEL_NAMES[currentLevel], pairCount[currentLevel], N_PAIRS);
    if (currentLevel == 0 && pairCount[0] == 0) {
      Serial.println(F("Send '0' (30 times, 10-15 s apart) OR send 'z' to auto-record 30 zero readings (10 s apart)."));
    } else if (pairCount[currentLevel] < N_PAIRS) {
      Serial.printf("Type reference airspeed (m/s) for reading #%d (wait 10-15 s between pairs):\n",
                    pairCount[currentLevel] + 1);
    } else {
      Serial.println(F("Level complete! Send 'c' if all levels are done, or 'level <0..3>' to select a level."));
    }
  }
}

void printStatus() {
  Serial.println(F("\n=== SESSION PROGRESS ==="));
  for (int lvl = 0; lvl < N_LEVELS; lvl++) {
    Serial.printf("  %s %s: %d / %d pairs\n",
                  (lvl == currentLevel) ? "->" : "  ",
                  LEVEL_NAMES[lvl], pairCount[lvl], N_PAIRS);
  }
  printPrompt();
}

void recordPair(float refVal, bool checkSpacing) {
  if (currentLevel < 0 || currentLevel >= N_LEVELS) currentLevel = 0;
  if (pairCount[currentLevel] >= N_PAIRS) {
    Serial.printf("%s already has %d pairs. Use 'level <0..3>' or 'c'.\n",
                  LEVEL_NAMES[currentLevel], N_PAIRS);
    return;
  }

  uint32_t now = millis();
  if (checkSpacing && pairCount[currentLevel] > 0 && lastRecordMs > 0) {
    uint32_t elapsedS = (now - lastRecordMs) / 1000;
    if (elapsedS < 10) {
      Serial.printf("NOTE: Only %lu s since last reading (protocol specifies 10-15 s spacing).\n",
                    (unsigned long)elapsedS);
    }
  }

  SampleReading s = takeSample();
  lastRecordMs = millis();

  lastRecordedLevel = currentLevel;
  int idx = pairCount[currentLevel]++;
  refData[currentLevel][idx] = refVal;
  rawData[currentLevel][idx] = s.rawMs;
  pinVData[currentLevel][idx] = s.pinV;

  if (idx == 0) {
    Serial.println(F("level,reading,pin_V,sensor_V,ref_m_s,raw_m_s,raw_abs_err_m_s"));
  }
  Serial.printf("%d,%d,%.3f,%.3f,%.2f,%.2f,%.2f\n",
                currentLevel, idx + 1, s.pinV, s.sensorV,
                refVal, s.rawMs, fabsf(s.rawMs - refVal));

  if (s.overVoltage) {
    Serial.println(F("WARNING: pin above 2.6 V! Disconnect and check the 10k-10k voltage divider."));
  }
  if (currentLevel > 0 && s.rawMs < STARTING_SPEED_MS) {
    Serial.printf("WARNING: raw speed (%.2f m/s) is below the %.2f m/s starting wind speed.\n",
                  s.rawMs, STARTING_SPEED_MS);
  }

  if (pairCount[currentLevel] == N_PAIRS) {
    Serial.printf("\nCompleted %d/%d readings for %s.\n",
                  N_PAIRS, N_PAIRS, LEVEL_NAMES[currentLevel]);
    // Advance automatically to the next incomplete level
    for (int nextLvl = 0; nextLvl < N_LEVELS; nextLvl++) {
      if (pairCount[nextLvl] < N_PAIRS) {
        currentLevel = nextLvl;
        Serial.printf("Advancing to %s. Record room air temperature before starting.\n",
                      LEVEL_NAMES[currentLevel]);
        printPrompt();
        return;
      }
    }
    Serial.println(F("All 4 levels complete! Send 'c' to compute calibration and Table 3.15."));
  }
}

void autoCaptureLevel0() {
  currentLevel = 0;
  pairCount[0] = 0;
  lastRecordedLevel = 0;
  Serial.println(F("\nAuto-recording Level 0 (No flow: 30 readings, 10 s apart, ref = 0.00 m/s)."));
  Serial.println(F("Ensure the fan is OFF and cups are still. Send 'a' to abort."));
  Serial.println(F("level,reading,pin_V,sensor_V,ref_m_s,raw_m_s,raw_abs_err_m_s"));

  for (int i = 0; i < N_PAIRS; i++) {
    if (i > 0) {
      uint32_t waitStart = millis();
      while (millis() - waitStart < LEVEL0_INTERVAL_MS) {
        bool abortReq = false;
        while (Serial.available()) {           // drain everything, so stray bytes cannot block the check
          char c = (char)Serial.read();
          if (c == 'a' || c == 'A') abortReq = true;
        }
        if (abortReq) {
          Serial.printf("Auto-capture aborted at %d/%d readings.\n", pairCount[0], N_PAIRS);
          printPrompt();
          return;
        }
        delay(20);
      }
    }

    SampleReading s = takeSample();
    refData[0][i] = 0.0f;
    rawData[0][i] = s.rawMs;
    pinVData[0][i] = s.pinV;
    pairCount[0] = i + 1;
    lastRecordMs = millis();

    Serial.printf("0,%d,%.3f,%.3f,0.00,%.2f,%.2f\n",
                  i + 1, s.pinV, s.sensorV, s.rawMs, s.rawMs);
    if (s.overVoltage) {
      Serial.println(F("WARNING: pin above 2.6 V! Check the voltage divider."));
    }
  }

  Serial.println(F("\nLevel 0 complete (30/30)."));
  int nxt = nextIncompleteLevel();
  if (nxt >= 0) {
    currentLevel = nxt;
    Serial.printf("Advancing to %s.\n", LEVEL_NAMES[currentLevel]);
  } else {
    Serial.println(F("All 4 levels complete! Send 'c' to compute calibration and Table 3.15."));
  }
  printPrompt();
}

void computeCalibration() {
  // Always print summary for any level that has recorded readings (even if stopping after Level 0)
  Serial.println();
  Serial.println(F("=== RECORDED LEVEL SUMMARY SO FAR ==="));
  for (int lvl = 0; lvl < N_LEVELS; lvl++) {
    int n = pairCount[lvl];
    if (n == 0) continue;
    double sumRef = 0.0, sumRaw = 0.0, sumAbsRaw = 0.0;
    for (int i = 0; i < n; i++) {
      sumRef += refData[lvl][i];
      sumRaw += rawData[lvl][i];
      sumAbsRaw += fabsf(rawData[lvl][i] - refData[lvl][i]);
    }
    float meanRef = (float)(sumRef / n);
    float meanRaw = (float)(sumRaw / n);
    float maeRaw = (float)(sumAbsRaw / n);
    double sumSq = 0.0;
    for (int i = 0; i < n; i++) {
      double d = rawData[lvl][i] - meanRaw;
      sumSq += d * d;
    }
    float sdRaw = (n > 1) ? (float)sqrt(sumSq / (n - 1)) : 0.0f;
    if (lvl == 0) {
      Serial.printf("Level 0 (No flow, n=%d): Zero Offset Mean = %.3f m/s, SD = %.3f m/s\n",
                    n, meanRaw, sdRaw);
    } else {
      Serial.printf("Level %d (n=%d): Ref Mean = %.3f m/s | Raw Mean = %.3f m/s | Raw SD = %.3f m/s | Raw MAE = %.3f m/s\n",
                    lvl, n, meanRef, meanRaw, sdRaw, maeRaw);
    }
  }

  // Check that Levels 1-3 have data for regression
  int nFlowTotal = pairCount[1] + pairCount[2] + pairCount[3];
  if (pairCount[1] < 2 || pairCount[2] < 2 || pairCount[3] < 2) {
    Serial.println(F("\nNOTE: Regression fit (V_ref = a + b * V_raw) requires at least 2 paired readings in each of Levels 1, 2, and 3."));
    printStatus();
    return;
  }

  bool fullProtocol = (pairCount[0] == N_PAIRS && pairCount[1] == N_PAIRS &&
                       pairCount[2] == N_PAIRS && pairCount[3] == N_PAIRS);
  if (!fullProtocol) {
    Serial.println(F("NOTE: Fewer than 30 readings in one or more levels; do not use for final thesis tables."));
  }

  // Ordinary least squares on all individual paired readings from Levels 1, 2, 3:
  // V_ref = a + b * V_raw
  double sumX = 0.0, sumY = 0.0;
  for (int lvl = 1; lvl < N_LEVELS; lvl++) {
    for (int i = 0; i < pairCount[lvl]; i++) {
      sumX += rawData[lvl][i];
      sumY += refData[lvl][i];
    }
  }
  double meanX = sumX / nFlowTotal;
  double meanY = sumY / nFlowTotal;

  double sxx = 0.0, syy = 0.0, sxy = 0.0;
  for (int lvl = 1; lvl < N_LEVELS; lvl++) {
    for (int i = 0; i < pairCount[lvl]; i++) {
      double dx = rawData[lvl][i] - meanX;
      double dy = refData[lvl][i] - meanY;
      sxx += dx * dx;
      syy += dy * dy;
      sxy += dx * dy;
    }
  }

  if (sxx <= 1e-12) {
    Serial.println(F("ERROR: Raw readings have zero variance across Levels 1-3; cannot fit slope."));
    return;
  }

  float b = (float)(sxy / sxx);
  float a = (float)(meanY - b * meanX);
  float r2 = (syy > 1e-12) ? (float)((sxy * sxy) / (sxx * syy)) : 0.0f;

  // Print Table 3.15 formatted data and compute per-level statistics
  LevelStats stats[N_LEVELS];
  float minFlowRaw = 1e9f, maxFlowRaw = -1e9f;

  Serial.println();
  Serial.println(F("========================================================================="));
  Serial.println(F("=== TABLE 3.15: AIRFLOW SENSOR VALIDATION DATA (ZTS-3000-FSJT-V05)    ==="));
  Serial.println(F("========================================================================="));
  Serial.println(F("level,reading,ref_m_s,raw_m_s,raw_abs_err_m_s,corrected_m_s,corr_abs_err_m_s,tol_m_s,within_tol"));

  for (int lvl = 0; lvl < N_LEVELS; lvl++) {
    int n = pairCount[lvl];
    LevelStats &st = stats[lvl];
    memset(&st, 0, sizeof(LevelStats));
    if (n == 0) continue;

    double sumRef = 0.0, sumRaw = 0.0, sumCorr = 0.0;
    double sumSignedRaw = 0.0, sumAbsRaw = 0.0;
    double sumSignedCorr = 0.0, sumAbsCorr = 0.0;
    int passCnt = 0;

    for (int i = 0; i < n; i++) {
      float ref = refData[lvl][i];
      float raw = rawData[lvl][i];
      // Do not apply linear fit to Level 0 (below starting wind speed)
      float corr = (lvl == 0) ? raw : (a + b * raw);
      float rawAbsErr = fabsf(raw - ref);
      float corrAbsErr = fabsf(corr - ref);
      float tol = fmaxf(ACC_REL_TOL * ref, ACC_ABS_TOL_MS);
      bool ok = (corrAbsErr <= tol + 1e-5f);
      if (ok) passCnt++;

      if (lvl > 0) {
        if (raw < minFlowRaw) minFlowRaw = raw;
        if (raw > maxFlowRaw) maxFlowRaw = raw;
      }

      sumRef += ref;
      sumRaw += raw;
      sumCorr += corr;
      sumSignedRaw += (raw - ref);
      sumAbsRaw += rawAbsErr;
      sumSignedCorr += (corr - ref);
      sumAbsCorr += corrAbsErr;

      Serial.printf("%d,%d,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%s\n",
                    lvl, i + 1, ref, raw, rawAbsErr, corr, corrAbsErr, tol,
                    (lvl == 0) ? "N/A" : (ok ? "PASS" : "FAIL"));
    }

    st.meanRef = (float)(sumRef / n);
    st.meanRaw = (float)(sumRaw / n);
    st.meanCorr = (float)(sumCorr / n);
    st.meanSignedErrRaw = (float)(sumSignedRaw / n);
    st.maeRaw = (float)(sumAbsRaw / n);
    st.meanSignedErrCorr = (float)(sumSignedCorr / n);
    st.maeCorr = (float)(sumAbsCorr / n);

    // Sample standard deviation (ddof = 1) for repeatability / noise
    double sumSqDiff = 0.0;
    for (int i = 0; i < n; i++) {
      double d = rawData[lvl][i] - st.meanRaw;
      sumSqDiff += d * d;
    }
    st.sdRaw = (n > 1) ? (float)sqrt(sumSqDiff / (n - 1)) : 0.0f;
    st.rsdRawPct = (st.meanRaw > 1e-6f) ? (st.sdRaw / st.meanRaw) * 100.0f : 0.0f;

    st.passCount = passCnt;
    st.passRatePct = (passCnt / (float)n) * 100.0f;
    st.accuracyPass = (st.passRatePct + 1e-4f >= ACC_PASS_FRACTION * 100.0f);
    st.repeatabilityPass = (st.rsdRawPct <= REPEATABILITY_MAX_PCT + 1e-4f);
  }

  Serial.println();
  Serial.println(F("=== LEVEL SUMMARY (Table 3.15 Summary Rows) ==="));
  if (pairCount[0] > 0) {
    Serial.printf("Level 0 (No flow, n=%d): Zero Offset Mean = %.3f m/s, SD = %.3f m/s\n",
                  pairCount[0], stats[0].meanRaw, stats[0].sdRaw);
  }
  Serial.println(F("level,n,ref_mean,raw_mean,raw_SD,raw_RSD_pct,raw_mean_err,raw_MAE,corr_mean,corr_mean_err,corr_MAE,within_tol_pct"));
  for (int lvl = 1; lvl < N_LEVELS; lvl++) {
    const LevelStats &st = stats[lvl];
    Serial.printf("%d,%d,%.3f,%.3f,%.3f,%.2f%%,%.3f,%.3f,%.3f,%.3f,%.3f,%.1f%% (%d/%d)\n",
                  lvl, pairCount[lvl], st.meanRef, st.meanRaw, st.sdRaw, st.rsdRawPct,
                  st.meanSignedErrRaw, st.maeRaw, st.meanCorr, st.meanSignedErrCorr,
                  st.maeCorr, st.passRatePct, st.passCount, pairCount[lvl]);
  }

  Serial.println();
  Serial.println(F("=== LINEAR CALIBRATION FIT (Levels 1-3 Pooled) ==="));
  Serial.printf("Equation:   V_c = %.6f + %.6f * V_raw\n", a, b);
  Serial.printf("Intercept:  a = %.6f m/s\n", a);
  Serial.printf("Slope:      b = %.6f\n", b);
  Serial.printf("R^2:        %.6f (n = %d paired flow readings)\n", r2, nFlowTotal);
  Serial.printf("Valid raw range: %.2f to %.2f m/s (do not apply outside this range or below %.2f m/s)\n",
                minFlowRaw, maxFlowRaw, STARTING_SPEED_MS);

  // Evaluate Table C validation criteria
  bool zeroStillOk = (pairCount[0] > 0) && (stats[0].meanRaw < STARTING_SPEED_MS);
  bool aboveStarting = (stats[1].meanRaw >= STARTING_SPEED_MS) &&
                       (stats[2].meanRaw >= STARTING_SPEED_MS) &&
                       (stats[3].meanRaw >= STARTING_SPEED_MS);
  bool monotonic = (stats[1].meanRaw < stats[2].meanRaw) &&
                   (stats[2].meanRaw < stats[3].meanRaw) &&
                   (!zeroStillOk || stats[0].meanRaw < stats[1].meanRaw);
  bool funcPass = zeroStillOk && aboveStarting && monotonic;

  bool accPassAll = stats[1].accuracyPass && stats[2].accuracyPass && stats[3].accuracyPass;
  bool repPassAll = stats[1].repeatabilityPass && stats[2].repeatabilityPass && stats[3].repeatabilityPass;
  bool overallPass = funcPass && accPassAll && repPassAll && fullProtocol;

  Serial.println();
  Serial.println(F("=== TABLE C: VALIDATION CRITERIA VERDICT ==="));
  Serial.printf("1. Sensor functionality (still near 0, rises across levels > 0.3 m/s): %s\n",
                funcPass ? "PASS" : "FAIL");
  Serial.printf("2. Accuracy (|V_c - V_ref| <= max(10%%, 0.2 m/s) for >=95%% per level): %s (L1=%.1f%%, L2=%.1f%%, L3=%.1f%%)\n",
                accPassAll ? "PASS" : "FAIL",
                stats[1].passRatePct, stats[2].passRatePct, stats[3].passRatePct);
  Serial.printf("3. Repeatability (SD <= 5%% of reading at each flow level):            %s (L1=%.2f%%, L2=%.2f%%, L3=%.2f%%)\n",
                repPassAll ? "PASS" : "FAIL",
                stats[1].rsdRawPct, stats[2].rsdRawPct, stats[3].rsdRawPct);
  Serial.printf("4. Zero offset (reported, not a pass/fail criterion):                  %.3f m/s (SD %.3f m/s)\n",
                stats[0].meanRaw, stats[0].sdRaw);
  Serial.printf("OVERALL VALIDATION VERDICT: %s\n",
                overallPass ? "PASS" : (fullProtocol ? "FAIL" : "INCOMPLETE (need 30 pairs/level)"));

  Serial.println();
  Serial.println(F("Paste-ready constants for the airflow node firmware:"));
  Serial.printf("constexpr float AIRFLOW_INTERCEPT_A = %.6ff;\n", a);
  Serial.printf("constexpr float AIRFLOW_SLOPE_B = %.6ff;\n", b);
  Serial.printf("constexpr float AIRFLOW_MIN_RAW_MS = %.2ff;\n", fmaxf(STARTING_SPEED_MS, minFlowRaw));
  Serial.printf("constexpr float AIRFLOW_MAX_RAW_MS = %.2ff;\n", maxFlowRaw);
}

bool parseFloatStrict(const String &s, float &out) {
  if (s.length() == 0) return false;
  char *endPtr = nullptr;
  out = strtof(s.c_str(), &endPtr);
  return (endPtr != s.c_str()) && (*endPtr == '\0') && !isnan(out) && !isinf(out) && (out >= 0.0f);
}

void handleCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  if (cmd == "s") {
    printStatus();
    return;
  }
  if (cmd == "z" || cmd == "z force") {
    if (pairCount[0] > 0 && cmd == "z") {
      Serial.printf("Level 0 already has %d readings. Send 'z force' to overwrite them.\n", pairCount[0]);
      return;
    }
    autoCaptureLevel0();
    return;
  }
  if (cmd == "u") {
    // Undo the most recent reading, even if auto-advance has already moved to the next level.
    int ul = (lastRecordedLevel >= 0) ? lastRecordedLevel : currentLevel;
    if (pairCount[ul] > 0) {
      pairCount[ul]--;
      currentLevel = ul;
      Serial.printf("Removed last reading. %s now has %d/%d pairs.\n",
                    LEVEL_NAMES[ul], pairCount[ul], N_PAIRS);
    } else {
      Serial.println(F("Nothing to undo."));
    }
    printPrompt();
    return;
  }
  if (cmd == "c") {
    computeCalibration();
    return;
  }
  if (cmd == "reset") {
    for (int i = 0; i < N_LEVELS; i++) pairCount[i] = 0;
    currentLevel = 0;
    lastRecordMs = 0;
    lastRecordedLevel = -1;
    Serial.println(F("All stored readings cleared."));
    printPrompt();
    return;
  }
  if (cmd.startsWith("level ")) {
    String arg = cmd.substring(6);
    arg.trim();
    int lvl = arg.toInt();
    if (lvl >= 0 && lvl < N_LEVELS && (lvl > 0 || arg == "0")) {
      currentLevel = lvl;
      Serial.printf("Switched to %s (%d/%d recorded). Send 'clear' to wipe this level.\n",
                    LEVEL_NAMES[currentLevel], pairCount[currentLevel], N_PAIRS);
      printPrompt();
    } else {
      Serial.println(F("Usage: level 0, level 1, level 2, or level 3"));
    }
    return;
  }
  if (cmd == "clear") {
    pairCount[currentLevel] = 0;
    Serial.printf("Cleared %s.\n", LEVEL_NAMES[currentLevel]);
    printPrompt();
    return;
  }

  float refVal = 0.0f;
  if (parseFloatStrict(cmd, refVal)) {
    if (currentLevel > 0 && refVal <= 0.0f) {
      Serial.println(F("Rejected: reference must be > 0 at Levels 1-3 (a zero would corrupt the regression). Check the handheld reading, or use 'level 0' for no-flow."));
      return;
    }
    recordPair(refVal, true);
    return;
  }

  Serial.println(F("Unknown command. Enter a reference airspeed (e.g. 2.15), or: z, u, level <0..3>, clear, s, c, reset"));
}

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  analogReadResolution(12);
  analogSetPinAttenuation(SIGNAL_PIN, ADC_11db);

  Serial.println(F("==================================================================="));
  Serial.println(F("ZTS-3000-FSJT-V05 Airflow Sensor Calibration & Validation (GPIO3)"));
  Serial.println(F("==================================================================="));
  Serial.println(F("Conversion: sensor_V = 2 * pin_V, V_raw = 6 * sensor_V = 12 * pin_V"));
  Serial.println(F("Setup: JisuLife Fan 7 at ~3 m, draft-free room. Record air temp at start/end of each level."));
  Serial.println(F("Commands: <ref_m_s> (record pair) | z (auto Level 0) | u (undo) | level <0..3> | s (status) | c (calibrate) | reset"));
  printPrompt();
}

void loop() {
  if (Serial.available()) {
    handleCommand(Serial.readStringUntil('\n'));
  }
}
