// Airflow node (node 4): ZTS-3000-FSJT-V05 anemometer at 10 Hz, raw speed in m/s, sent by ESP-NOW.
// Plan: documents/plans/2026-12-18_airflow_node_firmware.md
// ESP32-C3 Super Mini, ESP32 core 3.x, USB CDC On Boot: Enabled, Serial 115200. Built-in libraries only.
//
// Wiring (experiment/airflow_node_schematic.svg): sensor signal -> 10k -> GPIO3 -> 10k -> GND. Sensor on its own
// 12 V supply, grounds joined. NEVER connect 12 V to the ESP32-C3.
//
// Same conversion as the calibration run: one reading = mean of 20 ADC reads 5 ms apart (100 ms); pin volts x 2 =
// sensor volts; x 6 = m/s (0 to 30 m/s over 0 to 5 V). Sample k = the mean over START + k x 100 ms to + 100 ms.
// After START: 600 samples, 10 per packet, 60 packets. Values are RAW (uncalibrated) m/s as float.
//
// Packet (53 bytes): 13-byte header (espnow_proto.h; flags bit 0 = pin above 2.6 V in this packet),
// then 10 x speed (float).

#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include "espnow_proto.h"

// ======================= SETTINGS =======================
#define NODE_ID 4
#define CHANNEL 1  // same on every board
static const uint8_t RECEIVER_MAC[6] = {0x48, 0xF6, 0xEE, 0x11, 0xF2, 0x6C};  // board R (from its "BOOT,R,<mac>" line)

#define LONG_RANGE 1                // same value on R and the nodes (T3)
#define TX_POWER WIFI_POWER_8_5dBm  // used since T1
#define RESEND_SLOTS 64             // packets held while waiting for the receiver (64 s of data)
#define RESEND_DELAY_MS 100

constexpr uint8_t SIGNAL_PIN = 3;       // ADC1
constexpr float DIVIDER_RATIO = 2.0f;   // two equal resistors
constexpr float MS_PER_SENSOR_V = 6.0f; // 0-30 m/s over 0-5 V
constexpr float PIN_MAX_V = 2.6f;       // 2.5 V expected at full scale
constexpr uint32_t READ_US = 5000;      // one ADC read every 5 ms
constexpr int READS_PER_SAMPLE = 20;    // so one sample every 100 ms (10 Hz)
constexpr uint8_t PER_PACKET = 10;
constexpr uint16_t PACKETS = 60;        // 60 s
// ========================================================

// ADC averaging
static uint32_t sumMv = 0, maxMv = 0, nextReadUs = 0;
static int reads = 0;
static float liveSpeed = NAN, liveSensorV = NAN;  // latest sample, for the live view

// trial state
static bool running = false;
static volatile bool startReq = false, abortReq = false;
static volatile uint16_t startTrialReq = 0;
static volatile uint32_t startRxUs = 0;
static uint16_t trialId = 0;
static uint16_t lastStartTrial = 0xFFFF;  // trial id of the last START accepted
static uint16_t acked = 0;                // data packets acknowledged by the receiver in this trial
static uint32_t t0Ms = 0, sampleIdx = 0;
static float speedBuf[PER_PACKET];
static uint8_t errBits = 0;
static uint32_t overCount = 0;  // 100 ms windows above PIN_MAX_V in the current trial
static uint32_t ignoredStarts = 0, sentTotal = 0, okCount = 0, failCount = 0, lastStatMs = 0, lastLiveMs = 0;

static uint8_t buf[MAX_PACKET];

// echo queue for the connection check (callback pushes, loop pops)
static volatile uint16_t echoQ[32];
static volatile uint8_t echoHead = 0, echoTail = 0;

// one send outstanding at a time, so the send callback can be matched to it
static volatile bool txBusy = false, txDone = false, txOkLast = false;
static uint32_t txStartMs = 0;

struct Pending { uint8_t len; uint8_t data[MAX_PACKET]; };
static Pending pend[RESEND_SLOTS];
static uint8_t pHead = 0, pCount = 0;
static bool inflightData = false;
static uint32_t retryAtMs = 0, resent = 0, overflow = 0;
static uint8_t attempts = 0;

static void useLongRange(const uint8_t *mac) {
#if LONG_RANGE
  esp_now_rate_config_t rc = {};
  rc.phymode = WIFI_PHY_MODE_LR;
  rc.rate = WIFI_PHY_RATE_LORA_250K;
  if (esp_now_set_peer_rate_config(mac, &rc) != ESP_OK) Serial.println("ERR,long-range rate not set");
#endif
}

static void onSent(const wifi_tx_info_t *info, esp_now_send_status_t status) {
  if (status == ESP_NOW_SEND_SUCCESS) okCount++; else failCount++;
  txOkLast = (status == ESP_NOW_SEND_SUCCESS);
  txDone = true;
}

// Keep the callback minimal: copy what is needed and set flags.
static void onRecv(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len < (int)HEADER_SIZE) return;
  const PacketHeader *h = (const PacketHeader *)data;
  if (h->version != PROTO_VERSION) return;
  if (h->msg_type == MSG_CMD) {
    uint8_t next = (echoHead + 1) & 31;
    if (next != echoTail) { echoQ[echoHead] = h->seq; echoHead = next; }
  } else if (h->msg_type == MSG_START) {
    if (running && h->trial_id == trialId) { ignoredStarts++; return; }  // repeated START, same trial: ignore
    startRxUs = micros();
    startTrialReq = h->trial_id;
    startReq = true;
  } else if (h->msg_type == MSG_ABORT) {
    abortReq = true;
  }
}

static void queueData(const uint8_t *d, size_t len) {
  if (pCount == RESEND_SLOTS) {  // full: drop the oldest
    pHead = (pHead + 1) % RESEND_SLOTS;
    pCount--; overflow++; attempts = 0;
    inflightData = false;
  }
  Pending &q = pend[(pHead + pCount) % RESEND_SLOTS];
  q.len = len;
  memcpy(q.data, d, len);
  pCount++;
}

static void pumpResend() {
  if (txBusy) {
    if (!txDone && millis() - txStartMs < 1000) return;
    bool ok = txDone && txOkLast;
    txBusy = false;
    if (inflightData) {
      inflightData = false;
      if (ok) { pHead = (pHead + 1) % RESEND_SLOTS; pCount--; attempts = 0; acked++; }
      else retryAtMs = millis() + RESEND_DELAY_MS;
    }
  }
  if (pCount == 0 || (int32_t)(millis() - retryAtMs) < 0) return;
  txDone = false; txStartMs = millis();
  if (esp_now_send(RECEIVER_MAC, pend[pHead].data, pend[pHead].len) == ESP_OK) {
    txBusy = true; inflightData = true;
    if (attempts++ > 0) resent++;
  } else {
    failCount++; retryAtMs = millis() + RESEND_DELAY_MS;
  }
}

static NodeStatus makeStatus() {
  NodeStatus st = {};
  st.uptime_ms = millis();
  st.last_start_trial = lastStartTrial;
  st.packets_made = sentTotal > 0xFFFF ? 0xFFFF : sentTotal;
  st.packets_acked = acked;
  st.waiting = pCount;
  st.dropped = overflow > 0xFFFF ? 0xFFFF : overflow;
  st.send_fail = failCount > 0xFFFF ? 0xFFFF : failCount;
  st.running = running;
  return st;
}

static void sendHeaderOnly(uint8_t type, uint16_t trial, uint16_t s, const uint8_t *extra, size_t extraLen) {
  PacketHeader *h = (PacketHeader *)buf;
  h->version = PROTO_VERSION; h->msg_type = type; h->node_id = NODE_ID; h->flags = 0;
  h->trial_id = trial; h->seq = s; h->t_first_ms = running ? millis() - t0Ms : 0; h->count = 0;
  if (extra && extraLen) memcpy(buf + HEADER_SIZE, extra, extraLen);
  txDone = false; txStartMs = millis();
  if (esp_now_send(RECEIVER_MAC, buf, HEADER_SIZE + extraLen) == ESP_OK) txBusy = true;
}

// ---------------------------------------------------------------- trial
static void buildAndQueuePacket(uint16_t seq) {
  PacketHeader *h = (PacketHeader *)buf;
  h->version = PROTO_VERSION; h->msg_type = MSG_DATA; h->node_id = NODE_ID;
  h->flags = errBits;
  h->trial_id = trialId; h->seq = seq;
  h->t_first_ms = (uint32_t)seq * PER_PACKET * 100;  // scheduled start of the first 100 ms window
  h->count = PER_PACKET;
  memcpy(buf + HEADER_SIZE, speedBuf, sizeof(speedBuf));
  queueData(buf, HEADER_SIZE + sizeof(speedBuf));
  sentTotal++;
  errBits = 0;
}

static void beginTrial(uint16_t trial) {
  trialId = trial; lastStartTrial = trial; sampleIdx = 0; sentTotal = 0; acked = 0; errBits = 0; overCount = 0;
  pHead = pCount = 0; inflightData = false; attempts = 0;  // a new trial starts with an empty queue
  t0Ms = millis();
  sumMv = 0; maxMv = 0; reads = 0;  // sample 0 = the 100 ms window that starts now
  nextReadUs = micros();
  running = true;
}

// One finished 100 ms window: convert as in the calibration run and store it.
static void finishSample() {
  const float pinV = (sumMv / (float)READS_PER_SAMPLE) / 1000.0f;
  const float sensorV = pinV * DIVIDER_RATIO;
  const float speed = sensorV * MS_PER_SENSOR_V;
  const bool over = maxMv / 1000.0f > PIN_MAX_V;
  sumMv = 0; maxMv = 0; reads = 0;
  liveSpeed = speed; liveSensorV = sensorV;
  if (!running) return;
  if (over) { errBits = 1; overCount++; }
  speedBuf[sampleIdx % PER_PACKET] = speed;
  sampleIdx++;
  if (sampleIdx % PER_PACKET == 0) buildAndQueuePacket(sampleIdx / PER_PACKET - 1);
  if (sampleIdx >= (uint32_t)PACKETS * PER_PACKET) {
    running = false;
    Serial.printf("DONE,%d,trial%u,packets%lu,ok%lu,fail%lu,over_range_windows%lu\n", NODE_ID, trialId, (unsigned long)sentTotal, (unsigned long)okCount, (unsigned long)failCount, (unsigned long)overCount);
  }
}

void setup() {
  Serial.begin(115200);
  uint32_t w = millis();
  while (!Serial && millis() - w < 2000) delay(10);

  analogReadResolution(12);
  analogSetPinAttenuation(SIGNAL_PIN, ADC_11db);

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_ps(WIFI_PS_NONE);
  esp_wifi_set_channel(CHANNEL, WIFI_SECOND_CHAN_NONE);
#if LONG_RANGE
  if (esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR) != ESP_OK) Serial.println("ERR,long-range protocol not set");
#endif
  WiFi.setTxPower(TX_POWER);

  Serial.printf("BOOT,%d,%s,ch%d,lr%d\n", NODE_ID, WiFi.macAddress().c_str(), CHANNEL, LONG_RANGE);

  if (esp_now_init() != ESP_OK) { Serial.println("ERR,esp_now_init failed"); while (true) delay(1000); }
  esp_now_register_send_cb(onSent);
  esp_now_register_recv_cb(onRecv);
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, RECEIVER_MAC, 6);
  peer.channel = CHANNEL;
  peer.ifidx = WIFI_IF_STA;
  peer.encrypt = false;
  if (esp_now_add_peer(&peer) != ESP_OK) Serial.println("ERR,add_peer failed");
  useLongRange(RECEIVER_MAC);

  nextReadUs = micros();
}

void loop() {
  // ADC reads come first: one every 5 ms, 20 per sample
  while ((int32_t)(micros() - nextReadUs) >= 0) {
    nextReadUs += READ_US;
    uint32_t mv = analogReadMilliVolts(SIGNAL_PIN);
    sumMv += mv;
    if (mv > maxMv) maxMv = mv;
    if (++reads >= READS_PER_SAMPLE) finishSample();
  }

  // echo numbered commands back (the logger's connection check and live view)
  while (echoTail != echoHead && !txBusy) {
    uint16_t s = echoQ[echoTail];
    echoTail = (echoTail + 1) & 31;
    EchoReport rep = {};
    rep.status = makeStatus();
    rep.live[0] = liveSpeed; rep.live[1] = liveSensorV;
    sendHeaderOnly(MSG_ECHO, trialId, s, (const uint8_t *)&rep, sizeof(rep));
  }

  if (abortReq) {
    abortReq = false;
    running = false;
    Serial.printf("ABORT,%d,trial%u,packets%lu\n", NODE_ID, trialId, (unsigned long)sentTotal);
  }

  if (startReq) {
    startReq = false;
    uint32_t rx = startRxUs;
    beginTrial(startTrialReq);
    sendHeaderOnly(MSG_START_ACK, trialId, 0, (const uint8_t *)&rx, 4);
    Serial.printf("START,%d,trial%u\n", NODE_ID, trialId);
  }

  pumpResend();

  if (!running && millis() - lastLiveMs >= 2000) {  // bench check: what the sensor reads right now
    lastLiveMs = millis();
    Serial.printf("LIVE,speed_m_s%.2f,sensor_V%.3f\n", liveSpeed, liveSensorV);
  }

  if (millis() - lastStatMs >= 5000) {
    lastStatMs = millis();
    Serial.printf("RESEND,%d,waiting%u,resent%lu,dropped%lu\n", NODE_ID, pCount, (unsigned long)resent, (unsigned long)overflow);
    Serial.printf("STAT,%d,ms%lu,packets%lu,ok%lu,fail%lu,ignoredSTART%lu\n", NODE_ID, (unsigned long)lastStatMs, (unsigned long)sentTotal, (unsigned long)okCount, (unsigned long)failCount, (unsigned long)ignoredStarts);
  }
}
