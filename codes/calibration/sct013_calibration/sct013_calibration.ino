// SCT-013-030 calibration on the current node, against a CM-6156 clamp meter.
// Plan:   documents/plans/2026-12-14_sct013_calibration_firmware.md
// Wiring: experiment/current_node_schematic.svg  (CT signal on GPIO1)
//
// Board: ESP32-C3 Super Mini.
// Serial Monitor: 115200 baud, line ending "Newline", Tools > USB CDC On Boot > Enabled.
//
// The load wire is looped through the CM-6156 jaws several times (20 by default)
// and clamped once by the SCT-013. Type the number the CM-6156 shows; the sketch
// divides it by the number of turns.
// Mains voltage: use only the insulated test lead, never a bare or live wire.
//
// Serial commands:
//   L0         No load (noise floor)
//   L1 L2 L3   Loads of about 2, 4 and 6 A
//   <meter>    CM-6156 display value, e.g. 40.2 (stored as 40.2 / turns)
//   z          Record the 30 no-load readings by itself, 2 s apart ('a' stops)
//   t <n>      Set the number of turns through the CM-6156 (default 10)
//   m          Live readings on/off
//   d          30-minute drift check on the present load ('a' stops)
//   u          Undo the last reading      clear   Erase the chosen level
//   p          Print all stored rows      s       Show progress
//   c          Fit and print results      reset   Erase everything
//
// Readings are saved in flash until 'reset'.

#include <WiFi.h>
#include <Preferences.h>
#include <math.h>

constexpr uint8_t CT_PIN = 1;
constexpr float AMPS_PER_VOLT = 30.0f;       // SCT-013-030: 30 A = 1 V RMS
constexpr uint32_t SAMPLE_US = 1000;         // 1 kHz
constexpr int WINDOW_SAMPLES = 100;          // 100 ms = 6 cycles at 60 Hz
constexpr int WINDOWS_PER_READING = 10;      // one reading = 1 s average
constexpr int RECORD_WINDOWS = 20;           // a stored pair = the last 2 s
constexpr uint32_t CLIP_HIGH_MV = 2450;
constexpr uint32_t CLIP_LOW_MV = 100;

constexpr int N_LEVELS = 4;                  // 0 = no load
constexpr int N_PAIRS = 30;
constexpr uint32_t AUTO_INTERVAL_MS = 2000;
constexpr uint32_t DRIFT_MINUTES = 30;
constexpr int DRIFT_EDGE_MINUTES = 5;

// Provisional acceptance criteria.
constexpr float REL_TOL = 0.10f;             // corrected error, share of reference
constexpr float PASS_FRACTION = 0.95f;
constexpr float MAX_SD_PCT = 2.0f;           // SD of the node reading, % of its mean
constexpr float MAX_DRIFT_PCT = 2.0f;

const char *LEVEL_NAME[N_LEVELS] = { "No load", "Load 1 (~2 A)", "Load 2 (~4 A)", "Load 3 (~6 A)" };

struct Store {
  uint32_t magic;
  int turns;
  int count[N_LEVELS];
  float ref[N_LEVELS][N_PAIRS];
  float raw[N_LEVELS][N_PAIRS];
};
constexpr uint32_t MAGIC = 0x5C700001;

Store data;
Preferences prefs;
int currentLevel = -1;
int lastLevel = -1;
uint32_t lastRecordMs = 0;
bool live = false;

// Rolling record of the latest 100 ms windows.
float recent[RECORD_WINDOWS];
bool recentClip[RECORD_WINDOWS];
int recentNext = 0, recentCount = 0;

void clearReadings() {
  const int turns = (data.magic == MAGIC) ? data.turns : 10;
  memset(&data, 0, sizeof(data));
  data.magic = MAGIC;
  data.turns = turns;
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
    data.magic = 0;
    clearReadings();
  }
}

// RMS current of one 100 ms window, mean removed. Sets 'clipped' at ADC limits.
float windowCurrent(bool &clipped) {
  uint16_t buf[WINDOW_SAMPLES];
  uint32_t sum = 0;
  uint32_t next = micros();                  // schedule restarts for every window
  for (int i = 0; i < WINDOW_SAMPLES; i++) {
    while ((int32_t)(micros() - next) < 0) { }
    next += SAMPLE_US;
    const uint32_t mv = analogReadMilliVolts(CT_PIN);
    buf[i] = mv;
    sum += mv;
    if (mv > CLIP_HIGH_MV || mv < CLIP_LOW_MV) clipped = true;
  }
  const float mean = sum / (float)WINDOW_SAMPLES;
  float sq = 0;
  for (int i = 0; i < WINDOW_SAMPLES; i++) {
    const float d = buf[i] - mean;
    sq += d * d;
  }
  return sqrtf(sq / WINDOW_SAMPLES) / 1000.0f * AMPS_PER_VOLT;
}

float readCurrent(bool &clipped) {
  float sum = 0;
  clipped = false;
  for (int i = 0; i < WINDOWS_PER_READING; i++) sum += windowCurrent(clipped);
  return sum / WINDOWS_PER_READING;
}

void sampleWindow() {
  bool clipped = false;
  recent[recentNext] = windowCurrent(clipped);
  recentClip[recentNext] = clipped;
  recentNext = (recentNext + 1) % RECORD_WINDOWS;
  if (recentCount < RECORD_WINDOWS) recentCount++;
}

// Mean of the last 2 s. Samples first if 2 s are not yet on record.
float recentCurrent(bool &clipped) {
  while (recentCount < RECORD_WINDOWS) sampleWindow();
  float sum = 0;
  clipped = false;
  for (int i = 0; i < RECORD_WINDOWS; i++) {
    sum += recent[i];
    if (recentClip[i]) clipped = true;
  }
  return sum / RECORD_WINDOWS;
}

// True if the user sent 'a' while a long task was running.
bool abortRequested() {
  bool stop = false;
  while (Serial.available()) {
    const char c = Serial.read();
    if (c == 'a' || c == 'A') stop = true;
  }
  return stop;
}

void printStatus() {
  Serial.println();
  Serial.printf("=== LEVELS (CM-6156 turns: %d) ===\n", data.turns);
  bool allFull = true;
  for (int l = 0; l < N_LEVELS; l++) {
    Serial.printf("  %s L%d  %-14s %2d / %d%s\n", (l == currentLevel) ? "->" : "  ", l,
                  LEVEL_NAME[l], data.count[l], N_PAIRS, (data.count[l] == N_PAIRS) ? "  done" : "");
    if (data.count[l] < N_PAIRS) allFull = false;
  }
  if (allFull) {
    Serial.println(F("All levels complete. Send 'c'."));
  } else if (currentLevel < 0) {
    Serial.println(F("Choose a level: L0, L1, L2 or L3."));
  } else if (data.count[currentLevel] >= N_PAIRS) {
    Serial.println(F("This level is full. Choose another level."));
  } else if (currentLevel == 0) {
    Serial.println(F("Appliance OFF. Send 'z' to record the no-load readings."));
  } else {
    Serial.printf("Selected L%d. Type the CM-6156 reading for pair #%d.\n",
                  currentLevel, data.count[currentLevel] + 1);
  }
}

void printRows() {
  Serial.println(F("level,reading,ref_A,raw_A,turns"));
  for (int l = 0; l < N_LEVELS; l++) {
    for (int i = 0; i < data.count[l]; i++) {
      Serial.printf("%d,%d,%.4f,%.4f,%d\n", l, i + 1, data.ref[l][i], data.raw[l][i], data.turns);
    }
  }
}

// Reads the node and stores one pair. Returns false if nothing was stored.
bool recordPair(float ref) {
  if (currentLevel < 0 || data.count[currentLevel] >= N_PAIRS) {
    Serial.println(F("Reading NOT stored."));
    printStatus();
    return false;
  }
  bool clipped;
  const float raw = recentCurrent(clipped);
  if (clipped) {
    Serial.println(F("CLIP: signal outside the ADC range. Reading NOT stored; check the wiring."));
    return false;
  }

  const int l = currentLevel;
  const int i = data.count[l]++;
  data.ref[l][i] = ref;
  data.raw[l][i] = raw;
  lastLevel = l;
  lastRecordMs = millis();
  save();

  if (i == 0) Serial.println(F("level,reading,ref_A,raw_A"));
  Serial.printf("%d,%d,%.4f,%.4f\n", l, i + 1, ref, raw);
  if (l > 0 && fabsf(raw - ref) > 0.3f * ref) {
    Serial.println(F("WARNING: node and meter differ by over 30 %. Check the typed value, "
                     "the turns ('t <n>') and both clamps."));
  }
  if (data.count[l] == N_PAIRS) {
    Serial.printf("\n%s complete.\n", LEVEL_NAME[l]);
    printStatus();
  }
  return true;
}

void autoNoLoad() {
  currentLevel = 0;
  if (data.count[0] >= N_PAIRS) {
    Serial.println(F("No-load level is full. Send 'clear' first to redo it."));
    return;
  }
  Serial.println(F("Recording no-load readings, 2 s apart. Appliance must be OFF. 'a' stops."));
  while (data.count[0] < N_PAIRS) {
    recentCount = 0;                         // fresh 2 s for every reading
    if (!recordPair(0.0f)) return;
    const uint32_t start = millis();
    while (data.count[0] < N_PAIRS && millis() - start < AUTO_INTERVAL_MS) {
      if (abortRequested()) {
        Serial.println(F("Stopped."));
        return;
      }
      delay(20);
    }
  }
}

// Change in the mean current between the first and last 5 minutes of 30.
void driftCheck() {
  Serial.println(F("DRIFT CHECK: 30 minutes on a steady load. Stay with it. 'a' stops."));
  Serial.println(F("minute,mean_A"));
  double first = 0, last = 0;
  for (uint32_t minute = 0; minute < DRIFT_MINUTES; minute++) {
    const uint32_t start = millis();
    double sum = 0;
    int n = 0;
    while (millis() - start < 60000UL) {
      bool clipped;
      sum += readCurrent(clipped);
      n++;
      if (abortRequested()) {
        Serial.println(F("Stopped. No drift result."));
        return;
      }
    }
    const double mean = sum / n;
    Serial.printf("%lu,%.4f\n", (unsigned long)(minute + 1), mean);
    if (minute < DRIFT_EDGE_MINUTES) first += mean / DRIFT_EDGE_MINUTES;
    if (minute >= DRIFT_MINUTES - DRIFT_EDGE_MINUTES) last += mean / DRIFT_EDGE_MINUTES;
  }
  if (first < 0.2) {
    Serial.println(F("No load detected; drift not evaluated."));
    return;
  }
  const double pct = 100.0 * fabs(last - first) / first;
  Serial.printf("Drift: first 5 min %.4f A, last 5 min %.4f A, change %.2f %% : %s\n",
                first, last, pct, (pct <= MAX_DRIFT_PCT) ? "PASS" : "FAIL");
}

void meanSd(const float *x, int n, double &mean, double &sd) {
  mean = 0;
  for (int i = 0; i < n; i++) mean += x[i];
  mean /= n;
  double sq = 0;
  for (int i = 0; i < n; i++) sq += (x[i] - mean) * (x[i] - mean);
  sd = sqrt(sq / (n - 1));
}

void computeCalibration() {
  for (int l = 1; l < N_LEVELS; l++) {
    if (data.count[l] < 2) {
      Serial.println(F("Need readings at L1, L2 and L3 before fitting."));
      printStatus();
      return;
    }
  }

  double noiseFloor = 0;
  if (data.count[0] >= 2) {
    double mean, sd;
    meanSd(data.raw[0], data.count[0], mean, sd);
    noiseFloor = mean + 3 * sd;
    Serial.printf("\nNo load: mean %.4f A, SD %.4f A, noise floor (mean + 3 SD) %.4f A\n",
                  mean, sd, noiseFloor);
  } else {
    Serial.println(F("\nNOTE: no no-load readings, so the noise floor is not reported."));
  }

  // Ordinary least squares on all loaded pairs.
  double sx = 0, sy = 0;
  int n = 0;
  for (int l = 1; l < N_LEVELS; l++) {
    for (int i = 0; i < data.count[l]; i++) {
      sx += data.raw[l][i];
      sy += data.ref[l][i];
      n++;
    }
  }
  const double mx = sx / n, my = sy / n;
  double sxx = 0, syy = 0, sxy = 0;
  for (int l = 1; l < N_LEVELS; l++) {
    for (int i = 0; i < data.count[l]; i++) {
      const double dx = data.raw[l][i] - mx, dy = data.ref[l][i] - my;
      sxx += dx * dx;
      syy += dy * dy;
      sxy += dx * dy;
    }
  }
  if (sxx < 1e-9 || syy < 1e-9) {
    Serial.println(F("Readings do not change between levels; cannot fit."));
    return;
  }
  const double b = sxy / sxx;
  const double a = my - b * mx;
  const double r2 = (sxy * sxy) / (sxx * syy);

  bool accuracyOk = true, repeatOk = true, full = true;
  Serial.println(F("level,reading,ref_A,raw_A,corrected_A,corr_abs_err_A,tol_A,within_tol"));
  double maeRaw[N_LEVELS], maeCorr[N_LEVELS], meanRaw[N_LEVELS], sdPct[N_LEVELS], passPct[N_LEVELS];
  for (int l = 1; l < N_LEVELS; l++) {
    const int m = data.count[l];
    if (m < N_PAIRS) full = false;
    double sumRaw = 0, sumCorr = 0, sd;
    int passed = 0;
    for (int i = 0; i < m; i++) {
      const float ref = data.ref[l][i], raw = data.raw[l][i];
      const float corr = a + b * raw;
      const float tol = REL_TOL * ref;
      const bool ok = fabsf(corr - ref) <= tol;
      if (ok) passed++;
      sumRaw += fabsf(raw - ref);
      sumCorr += fabsf(corr - ref);
      Serial.printf("%d,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%s\n", l, i + 1, ref, raw, corr,
                    fabsf(corr - ref), tol, ok ? "PASS" : "FAIL");
    }
    meanSd(data.raw[l], m, meanRaw[l], sd);
    maeRaw[l] = sumRaw / m;
    maeCorr[l] = sumCorr / m;
    sdPct[l] = 100.0 * sd / meanRaw[l];
    passPct[l] = 100.0 * passed / m;
    if ((float)passed / m < PASS_FRACTION) accuracyOk = false;
    if (sdPct[l] > MAX_SD_PCT) repeatOk = false;
  }

  Serial.println(F("\nlevel,n,mean_raw_A,raw_MAE_A,corr_MAE_A,SD_pct,within_tol_pct"));
  for (int l = 1; l < N_LEVELS; l++) {
    Serial.printf("%d,%d,%.4f,%.4f,%.4f,%.2f,%.1f\n", l, data.count[l], meanRaw[l],
                  maeRaw[l], maeCorr[l], sdPct[l], passPct[l]);
    if (meanRaw[l] < noiseFloor) {
      Serial.printf("WARNING: level %d is below the noise floor.\n", l);
    }
  }
  Serial.printf("\nFit: ref = %.6f + %.6f * raw   (R^2 = %.6f, n = %d)\n", a, b, r2, n);
  Serial.printf("Valid only from %.2f to %.2f A (raw).\n", meanRaw[1], meanRaw[3]);
  Serial.printf("Accuracy (within +/-%.0f %% for >= 95 %% per level): %s\n",
                100 * REL_TOL, accuracyOk ? "PASS" : "FAIL");
  Serial.printf("Repeatability (SD <= %.0f %% of reading per level): %s\n",
                MAX_SD_PCT, repeatOk ? "PASS" : "FAIL");
  Serial.printf("RESULT: %s (drift is checked separately with 'd')\n",
                !full ? "INCOMPLETE (need 30 pairs at L1-L3)" : (accuracyOk && repeatOk) ? "PASS" : "FAIL");
  Serial.printf("\nconstexpr float CT_A = %.6ff, CT_B = %.6ff;\n", a, b);
}

void handleCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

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
  } else if (cmd == "z") {
    live = false;
    autoNoLoad();
    recentCount = 0;
  } else if (cmd == "d") {
    live = false;
    driftCheck();
    recentCount = 0;
  } else if (cmd.startsWith("t ")) {
    const int turns = cmd.substring(2).toInt();
    bool loaded = data.count[1] + data.count[2] + data.count[3] > 0;
    if (turns < 1 || turns > 50) {
      Serial.println(F("Turns must be 1 to 50."));
    } else if (loaded && turns != data.turns) {
      Serial.println(F("Loaded readings already stored with other turns. Save them ('p'), then 'reset'."));
    } else {
      data.turns = turns;
      save();
    }
    printStatus();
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
    clearReadings();
    save();
    currentLevel = -1;
    lastLevel = -1;
    Serial.println(F("All readings erased."));
    printStatus();
  } else if (cmd.length() == 2 && (cmd[0] == 'L' || cmd[0] == 'l') && cmd[1] >= '0' && cmd[1] <= '3') {
    currentLevel = cmd[1] - '0';
    printStatus();
  } else {
    char *end = nullptr;
    const float meter = strtof(cmd.c_str(), &end);
    if (end == cmd.c_str() || *end != '\0' || isnan(meter) || meter < 0.0f || meter > 1000.0f) {
      Serial.println(F("Unknown command. L0-L3, CM-6156 reading, z, t <n>, m, d, u, clear, p, s, c, reset"));
      return;
    }
    if (currentLevel > 0 && meter <= 0.0f) {
      Serial.println(F("Rejected: a loaded level needs a meter reading above 0."));
      return;
    }
    if (lastRecordMs > 0 && millis() - lastRecordMs < 2000) {
      Serial.println(F("NOTE: less than 2 s since the last reading."));
    }
    recordPair(meter / data.turns);
  }
}

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  analogReadResolution(12);
  analogSetPinAttenuation(CT_PIN, ADC_11db);

  // Radio on, as it will be in the field.
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);

  prefs.begin("ctcal", false);
  load();

  Serial.println(F("SETTLING (5 s)"));
  delay(5000);
  Serial.println(F("SCT-013 calibration (GPIO1) against the CM-6156"));
  Serial.println(F("Commands: L0-L3 | <meter> | z | t <n> | m | d | u | clear | p | s | c | reset"));
  printStatus();
}

void loop() {
  if (Serial.available()) handleCommand(Serial.readStringUntil('\n'));

  sampleWindow();                            // keeps the last 2 s ready for Enter

  static uint32_t lastPrintMs = 0;
  if (live && millis() - lastPrintMs >= 1000) {
    lastPrintMs = millis();
    bool clipped;
    const float amps = recentCurrent(clipped);
    Serial.printf("live  %.4f A%s\n", amps, clipped ? "  CLIP" : "");
  }
}
