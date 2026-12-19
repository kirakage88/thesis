// Current node fallback test: upload to Supabase over Wi-Fi (fake counter data, 10 Hz, one row per second).
// Plan: documents/plans/2026-12-17_current_node_wifi_supabase_fallback.md
// ESP32-C3 Super Mini, core 3.x, USB CDC On Boot: Enabled, Serial 115200.
// Before flashing: fill secrets.h and run supabase_setup.sql once.

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <sys/time.h>
#include "secrets.h"

#define NODE_ID 2
#define TX_POWER WIFI_POWER_8_5dBm  // the setting these boards needed in T1
#define BUFFER_ROWS 600             // rows held while offline (10 minutes); oldest dropped when full
#define BATCH_ROWS 20               // most rows sent in one request

struct Row {
  uint32_t seq;
  int64_t tMs;
  uint32_t first;  // counter value of the first sample
};

static QueueHandle_t rows;
static uint32_t bootId;
static volatile uint32_t uploaded = 0, dropped = 0, errors = 0;
static volatile int lastCode = 0;

static int64_t utcMs() {
  struct timeval tv;
  gettimeofday(&tv, nullptr);
  return (int64_t)tv.tv_sec * 1000 + tv.tv_usec / 1000;
}

// Sending runs in its own task so a slow request never delays sampling.
static void uploadTask(void *) {
  static Row batch[BATCH_ROWS];
  int n = 0;
  WiFiClientSecure tls;
  tls.setInsecure();  // test only: the server certificate is not checked
  HTTPClient http;
  http.setReuse(true);
  for (;;) {
    while (n < BATCH_ROWS && xQueueReceive(rows, &batch[n], n == 0 ? pdMS_TO_TICKS(1000) : 0) == pdTRUE) n++;
    if (n == 0) continue;
    if (WiFi.status() != WL_CONNECTED) { vTaskDelay(pdMS_TO_TICKS(500)); continue; }

    String body = "[";
    for (int i = 0; i < n; i++) {
      char head[180];
      snprintf(head, sizeof(head), "%s{\"node_id\":%d,\"boot_id\":%lu,\"seq\":%lu,\"t_first_utc_ms\":%lld,\"rssi\":%d,\"samples\":[",
               i ? "," : "", NODE_ID, (unsigned long)bootId, (unsigned long)batch[i].seq, (long long)batch[i].tMs, (int)WiFi.RSSI());
      body += head;
      for (int k = 0; k < 10; k++) { if (k) body += ','; body += String(batch[i].first + k); }
      body += "]}";
    }
    body += "]";

    http.begin(tls, String(SUPABASE_URL) + "/rest/v1/current_readings");
    http.setTimeout(8000);
    http.addHeader("apikey", SUPABASE_KEY);
    http.addHeader("Authorization", String("Bearer ") + SUPABASE_KEY);
    http.addHeader("Content-Type", "application/json");
    http.addHeader("Prefer", "return=minimal");
    lastCode = http.POST(body);
    http.end();

    if (lastCode >= 200 && lastCode < 300) { uploaded += n; n = 0; }  // only now are the rows let go
    else { errors++; vTaskDelay(pdMS_TO_TICKS(1000)); }              // keep the batch and try again
  }
}

void setup() {
  Serial.begin(115200);
  uint32_t w = millis();
  while (!Serial && millis() - w < 2000) delay(10);
  bootId = esp_random();

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  WiFi.setTxPower(TX_POWER);
  Serial.println("BOOT,waiting for Wi-Fi and time");
  while (WiFi.status() != WL_CONNECTED) { delay(1000); Serial.printf("WIFI,status%d\n", WiFi.status()); }
  configTime(0, 0, "pool.ntp.org", "time.google.com");
  while (utcMs() < 1700000000000LL) delay(200);
  Serial.printf("BOOT,%d,boot_id%lu,rssi%d\n", NODE_ID, (unsigned long)bootId, (int)WiFi.RSSI());

  rows = xQueueCreate(BUFFER_ROWS, sizeof(Row));
  xTaskCreate(uploadTask, "upload", 8192, nullptr, 1, nullptr);
}

void loop() {
  static uint32_t seq = 0, nextMs = millis() + 1000, lastStat = 0;
  if ((int32_t)(millis() - nextMs) >= 0) {
    nextMs += 1000;
    Row r = {seq, utcMs() - 900, seq * 10};
    seq++;
    if (xQueueSend(rows, &r, 0) != pdTRUE) {
      Row old;
      xQueueReceive(rows, &old, 0);
      xQueueSend(rows, &r, 0);
      dropped++;
    }
  }
  if (millis() - lastStat >= 5000) {
    lastStat = millis();
    Serial.printf("STAT,made%lu,uploaded%lu,waiting%u,dropped%lu,errors%lu,http%d,rssi%d\n", (unsigned long)seq,
                  (unsigned long)uploaded, (unsigned)uxQueueMessagesWaiting(rows), (unsigned long)dropped,
                  (unsigned long)errors, lastCode, (int)WiFi.RSSI());
  }
}
