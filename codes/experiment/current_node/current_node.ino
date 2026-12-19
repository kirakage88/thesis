// Current node (node 2): SCT-013 RMS current at 10 Hz, raw amps, uploaded to Supabase over Wi-Fi. No START command:
// the node records all the time and the laptop logger cuts each trial out by time (decided 2026-12-18).
// Plan: documents/plans/2026-12-18_current_node_firmware.md
// ESP32-C3 Super Mini, core 3.x, USB CDC On Boot: Enabled, Serial 115200.
// Before flashing: fill secrets.h (copy secrets.example.h) and run supabase_setup.sql once (same table as current_wifi_test).
//
// Measurement as in the calibration run (sct013_calibration): SCT-013-030 (30 A = 1 V) on GPIO1, 12-bit, 11 dB, 1 kHz.
// One sample = RMS of 100 ms (100 readings, mean removed, 6 cycles at 60 Hz) x 30 A/V = RAW amps at the node.
// Calibration (ref = a + b x raw, and the number of turns) is applied on the laptop.
// A window with a reading at the ADC limits is sent as null (the logger turns it into NaN).
// One Supabase row per second = 10 samples; samples are placed on the trial by their UTC time.

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <sys/time.h>
#include <math.h>
#include "secrets.h"

#define NODE_ID 2
#define TX_POWER WIFI_POWER_8_5dBm  // the setting these boards needed in T1
#define BUFFER_ROWS 600             // rows held while offline (10 minutes); oldest dropped when full
#define BATCH_ROWS 20               // most rows sent in one request

constexpr uint8_t CT_PIN = 1;
constexpr float AMPS_PER_VOLT = 30.0f;  // SCT-013-030: 30 A = 1 V RMS
constexpr int WINDOW_SAMPLES = 100;     // 100 ms at 1 kHz
constexpr uint32_t CLIP_HIGH_MV = 2450;
constexpr uint32_t CLIP_LOW_MV = 100;

struct Row {
  uint32_t seq;
  int64_t tMs;  // UTC time of the first sample
  float s[10];  // raw amps RMS, NaN = clipped window
};

static QueueHandle_t rows;
static uint32_t bootId;
static volatile uint32_t uploaded = 0, dropped = 0, errors = 0, made = 0, clippedWindows = 0;
static volatile int lastCode = 0;
static volatile uint32_t lastOkMs = 0;  // millis() of the last accepted upload
static volatile float liveAmps = NAN;
static volatile bool liveClipped = false;

static int64_t utcMs() {
  struct timeval tv;
  gettimeofday(&tv, nullptr);
  return (int64_t)tv.tv_sec * 1000 + tv.tv_usec / 1000;
}

// Sampling runs in its own task, one ADC reading per 1 ms tick, above the upload task so a slow request never delays it.
static void samplerTask(void *) {
  TickType_t last = xTaskGetTickCount();
  Row r = {};
  int w = 0;            // window within the row (0 to 9)
  int n = 0;            // reading within the window
  uint64_t sum = 0, sq = 0;
  bool clipped = false;
  uint32_t seq = 0;
  for (;;) {
    vTaskDelayUntil(&last, 1);
    if (n == 0 && w == 0) r.tMs = utcMs();  // start of the row's first window
    const uint32_t mv = analogReadMilliVolts(CT_PIN);
    sum += mv; sq += (uint64_t)mv * mv;
    if (mv > CLIP_HIGH_MV || mv < CLIP_LOW_MV) clipped = true;
    if (++n < WINDOW_SAMPLES) continue;

    const double mean = (double)sum / WINDOW_SAMPLES;
    const double var = (double)sq / WINDOW_SAMPLES - mean * mean;
    const float amps = clipped ? NAN : (float)(sqrt(var > 0 ? var : 0) / 1000.0 * AMPS_PER_VOLT);
    if (clipped) clippedWindows++;
    liveAmps = amps; liveClipped = clipped;
    r.s[w] = amps;
    n = 0; sum = 0; sq = 0; clipped = false;
    if (++w < 10) continue;

    w = 0;
    r.seq = seq++;
    made = seq;
    if (xQueueSend(rows, &r, 0) != pdTRUE) {  // full: drop the oldest
      Row old;
      xQueueReceive(rows, &old, 0);
      xQueueSend(rows, &r, 0);
      dropped++;
    }
  }
}

// Uploading runs in its own task so a slow request never delays sampling.
static void uploadTask(void *) {
  static Row batch[BATCH_ROWS];
  int n = 0;
  WiFiClientSecure tls;
  tls.setInsecure();  // the server certificate is not checked (same as the test)
  HTTPClient http;
  http.setReuse(true);
  for (;;) {
    if (n == 0) vTaskDelay(pdMS_TO_TICKS(4000));  // one request every 4 s (about 4 rows), not one per row
    while (n < BATCH_ROWS && xQueueReceive(rows, &batch[n], n == 0 ? pdMS_TO_TICKS(1000) : 0) == pdTRUE) n++;
    if (n == 0) continue;
    if (WiFi.status() != WL_CONNECTED) { vTaskDelay(pdMS_TO_TICKS(500)); continue; }
    if (lastOkMs && millis() - lastOkMs > 45000) {  // nothing accepted for 45 s: start Wi-Fi again
      WiFi.disconnect(); WiFi.reconnect();
      lastOkMs = millis();
      vTaskDelay(pdMS_TO_TICKS(3000));
      continue;
    }

    String body = "[";
    for (int i = 0; i < n; i++) {
      char head[180];
      snprintf(head, sizeof(head), "%s{\"node_id\":%d,\"boot_id\":%lu,\"seq\":%lu,\"t_first_utc_ms\":%lld,\"rssi\":%d,\"samples\":[",
               i ? "," : "", NODE_ID, (unsigned long)bootId, (unsigned long)batch[i].seq, (long long)batch[i].tMs, (int)WiFi.RSSI());
      body += head;
      for (int k = 0; k < 10; k++) {
        if (k) body += ',';
        if (isnan(batch[i].s[k])) body += "null";
        else { char v[16]; snprintf(v, sizeof(v), "%.4f", batch[i].s[k]); body += v; }
      }
      body += "]}";
    }
    body += "]";

    http.begin(tls, String(SUPABASE_URL) + "/rest/v1/current_readings");
    http.setConnectTimeout(4000);
    http.setTimeout(6000);
    http.addHeader("apikey", SUPABASE_KEY);
    http.addHeader("Authorization", String("Bearer ") + SUPABASE_KEY);
    http.addHeader("Content-Type", "application/json");
    http.addHeader("Prefer", "return=minimal");
    lastCode = http.POST(body);
    http.end();

    if (lastCode >= 200 && lastCode < 300) { uploaded += n; n = 0; lastOkMs = millis(); }  // only now are the rows let go
    else {
      errors++;
      tls.stop();                  // drop a possibly dead connection so the retry opens a fresh one
      vTaskDelay(pdMS_TO_TICKS(1000));  // keep the batch and try again
    }
  }
}

void setup() {
  Serial.begin(115200);
  uint32_t w = millis();
  while (!Serial && millis() - w < 2000) delay(10);
  bootId = esp_random();

  analogReadResolution(12);
  analogSetPinAttenuation(CT_PIN, ADC_11db);

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  WiFi.setTxPower(TX_POWER);
  Serial.println("BOOT,waiting for Wi-Fi and time");
  for (int tries = 1; WiFi.status() != WL_CONNECTED; tries++) {
    delay(1000);
    Serial.printf("WIFI,status%d\n", WiFi.status());
    if (tries % 10 == 0) { WiFi.disconnect(); WiFi.begin(WIFI_SSID, WIFI_PASS); }  // stuck at status 6: start the connection again
  }
  configTime(0, 0, "pool.ntp.org", "time.google.com");
  while (utcMs() < 1700000000000LL) delay(200);
  Serial.printf("BOOT,%d,boot_id%lu,rssi%d\n", NODE_ID, (unsigned long)bootId, (int)WiFi.RSSI());

  rows = xQueueCreate(BUFFER_ROWS, sizeof(Row));
  xTaskCreate(uploadTask, "upload", 8192, nullptr, 1, nullptr);
  xTaskCreate(samplerTask, "sampler", 4096, nullptr, 4, nullptr);
}

void loop() {
  static uint32_t lastStat = 0, lastLive = 0;
  if (millis() - lastLive >= 2000) {  // bench check: what the sensor reads right now
    lastLive = millis();
    Serial.printf("LIVE,amps%.3f,clipped%d\n", (float)liveAmps, (int)liveClipped);
  }
  if (millis() - lastStat >= 5000) {
    lastStat = millis();
    Serial.printf("STAT,made%lu,uploaded%lu,waiting%u,dropped%lu,errors%lu,clipped_windows%lu,http%d,rssi%d,wifi%d,since_ok_s%lu\n", (unsigned long)made,
                  (unsigned long)uploaded, (unsigned)uxQueueMessagesWaiting(rows), (unsigned long)dropped,
                  (unsigned long)errors, (unsigned long)clippedWindows, lastCode, (int)WiFi.RSSI(), (int)WiFi.status(),
                  (unsigned long)(lastOkMs ? (millis() - lastOkMs) / 1000 : 0));
  }
  delay(50);
}
