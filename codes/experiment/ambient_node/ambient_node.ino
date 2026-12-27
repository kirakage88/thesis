// Ambient node (node 1): BME280 temperature and RH at 10 Hz, three DS18B20 probes at 1 Hz, sent by ESP-NOW.
// Plan: documents/plans/2026-12-18_ambient_node_firmware.md
// ESP32-C3 Super Mini, ESP32 core 3.x, USB CDC On Boot: Enabled, Serial 115200.
//
// Wiring: BME280 at 0x76 (SDA GPIO8, SCL GPIO9). DS18B20 data on GPIO10 with a 4.7k pull-up to 3V3.
// Needs the libraries in codes/experiment/libraries (Adafruit BME280, Unified Sensor, BusIO, OneWire, DallasTemperature).
//
// The receiver sends START (broadcast); the node then records 600 readings (60 s at 10 Hz) and sends them in 60 packets.
// Values are RAW: no calibration, no pressure, no voltage. The laptop applies calibration later.
//
// Packet (109 bytes): 13-byte header (espnow_proto.h; flags bit 0 = BME280 problem, bits 1 to 3 = probe A to C problem),
// then 10 x (temperature float, RH float), probe A, B, C floats (NaN = none), and the time of that probe reading
// as int32 ms relative to START (negative = taken before START).

#include <WiFi.h>
#include <Wire.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <math.h>
#include "espnow_proto.h"

// ======================= SETTINGS =======================
#define NODE_ID 1
#define CHANNEL 1  // same on every board
static const uint8_t RECEIVER_MAC[6] = {0x48, 0xF6, 0xEE, 0x11, 0xF2, 0x6C};  // board R (from its "BOOT,R,<mac>" line)

#define LONG_RANGE 1                // same value on R and the nodes (T3)
#define TX_POWER WIFI_POWER_8_5dBm  // used since T1
#define RESEND_SLOTS 64             // packets held while waiting for the receiver (64 s of data)
#define RESEND_DELAY_MS 100

constexpr uint8_t BME_ADDR = 0x76;
constexpr uint8_t SDA_PIN = 8, SCL_PIN = 9;
constexpr uint8_t ONE_WIRE_PIN = 10;
constexpr uint32_t SAMPLE_US = 100000;  // 10 Hz
constexpr uint8_t PER_PACKET = 10;
constexpr uint16_t PACKETS = 60;        // 60 s
constexpr uint32_t PROBE_PERIOD_MS = 1000;
constexpr uint32_t PROBE_READ_AFTER_MS = 800;  // 12-bit conversion takes about 750 ms

DeviceAddress probeAddr[3] = {  // from ds18b20_calibration (probes A, B, C)
    {0x28, 0xD9, 0x36, 0x87, 0x00, 0xD5, 0x4E, 0xF5},
    {0x28, 0x67, 0xCC, 0x87, 0x00, 0x0A, 0x7B, 0x3B},
    {0x28, 0x2A, 0x70, 0x87, 0x00, 0x09, 0x59, 0xA0},
};
// ========================================================

Adafruit_BME280 bme;
OneWire oneWire(ONE_WIRE_PIN);
DallasTemperature probes(&oneWire);
static bool bmeReady = false;
static float liveT = NAN, liveRH = NAN;  // latest BME280 reading, for the logger's live view

// sensor state
static float probeVal[3] = {NAN, NAN, NAN};
static uint32_t probeReadMs = 0;  // millis() when the latest probe values were read; 0 = none yet
static uint32_t nextProbeRequestMs = 0, probeReadAtMs = 0;
static bool probeBusy = false;
static uint16_t probeFails[3] = {0, 0, 0};  // failed probe readings during the current trial
static uint8_t probeBad = 0;  // bits 0 to 2: probe A to C gave no valid value

// trial state
static bool running = false;
static volatile bool startReq = false, abortReq = false;
static volatile uint16_t startTrialReq = 0;
static volatile uint32_t startRxUs = 0;
static uint16_t trialId = 0;
static uint16_t lastStartTrial = 0xFFFF;  // trial id of the last START accepted
static uint16_t acked = 0;                // data packets acknowledged by the receiver in this trial
static uint32_t t0Ms = 0, t0Us = 0, sampleIdx = 0, nextSampleUs = 0;
static float tempBuf[PER_PACKET], rhBuf[PER_PACKET];
static uint8_t errBits = 0;  // BME280 problem seen in the current packet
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

// ---------------------------------------------------------------- probes (1 Hz, never blocks)
static void serviceProbes() {
  uint32_t now = millis();
  if (!probeBusy && (int32_t)(now - nextProbeRequestMs) >= 0) {
    probes.requestTemperatures();  // asynchronous: returns at once
    probeBusy = true;
    probeReadAtMs = now + PROBE_READ_AFTER_MS;
    nextProbeRequestMs += PROBE_PERIOD_MS;
    if ((int32_t)(now - nextProbeRequestMs) > 0) nextProbeRequestMs = now + PROBE_PERIOD_MS;  // fell behind
  } else if (probeBusy && (int32_t)(now - probeReadAtMs) >= 0) {
    uint8_t bad = 0;
    for (int p = 0; p < 3; p++) {
      float t = probes.getTempC(probeAddr[p]);
      for (int retry = 0; retry < 2 && (t == DEVICE_DISCONNECTED_C || t == 85.0f); retry++) t = probes.getTempC(probeAddr[p]);  // a bus glitch (CRC) is often gone on the second read
      if (t == DEVICE_DISCONNECTED_C || t == 85.0f) { probeVal[p] = NAN; bad |= 1 << p; if (running) probeFails[p]++; }
      else probeVal[p] = t;
    }
    probeBad = bad;
    probeReadMs = millis() ? millis() : 1;
    probeBusy = false;
  }
}

// ---------------------------------------------------------------- BME280
static void tryBme() {
  if (bmeReady) return;
  Wire.beginTransmission(BME_ADDR);
  if (Wire.endTransmission() == 0) bmeReady = bme.begin(BME_ADDR, &Wire);  // library defaults, as in the calibration run
}

static void readBme(float &t, float &rh) {
  t = rh = NAN;
  if (!bmeReady) return;
  t = bme.readTemperature();
  rh = bme.readHumidity();
}

// ---------------------------------------------------------------- trial
static void buildAndQueuePacket(uint16_t seq) {
  PacketHeader *h = (PacketHeader *)buf;
  h->version = PROTO_VERSION; h->msg_type = MSG_DATA; h->node_id = NODE_ID;
  h->flags = errBits | (probeBad << 1);
  h->trial_id = trialId; h->seq = seq;
  h->t_first_ms = (uint32_t)seq * PER_PACKET * (SAMPLE_US / 1000);  // scheduled time of the first reading
  h->count = PER_PACKET;
  uint8_t *p = buf + HEADER_SIZE;
  for (int i = 0; i < PER_PACKET; i++) {
    memcpy(p, &tempBuf[i], 4); p += 4;
    memcpy(p, &rhBuf[i], 4); p += 4;
  }
  for (int k = 0; k < 3; k++) { memcpy(p, &probeVal[k], 4); p += 4; }
  int32_t tProbe = probeReadMs ? (int32_t)(probeReadMs - t0Ms) : INT32_MIN;
  memcpy(p, &tProbe, 4); p += 4;
  queueData(buf, p - buf);
  sentTotal++;
  errBits = 0;
}

static void beginTrial(uint16_t trial) {
  trialId = trial; lastStartTrial = trial; sampleIdx = 0; sentTotal = 0; acked = 0; errBits = 0; probeFails[0] = probeFails[1] = probeFails[2] = 0;
  pHead = pCount = 0; inflightData = false; attempts = 0;  // a new trial starts with an empty queue
  t0Ms = millis(); t0Us = micros();
  nextSampleUs = t0Us;  // reading 0 is taken at START
  running = true;
}

void setup() {
  Serial.begin(115200);
#if ARDUINO_USB_CDC_ON_BOOT
  Serial.setTxTimeoutMs(0);  // never wait for the USB port: with no program reading it, prints are dropped instead of stalling loop()
#endif
  uint32_t w = millis();
  while (!Serial && millis() - w < 2000) delay(10);

  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(400000);
  probes.begin();
  probes.setResolution(12);
  probes.setWaitForConversion(false);
  tryBme();

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_ps(WIFI_PS_NONE);
  esp_wifi_set_channel(CHANNEL, WIFI_SECOND_CHAN_NONE);
#if LONG_RANGE
  if (esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR) != ESP_OK) Serial.println("ERR,long-range protocol not set");
#endif
  WiFi.setTxPower(TX_POWER);

  Serial.printf("BOOT,%d,%s,ch%d,bme%d,probes_on_bus%d,lr%d\n", NODE_ID, WiFi.macAddress().c_str(), CHANNEL, bmeReady, probes.getDeviceCount(), LONG_RANGE);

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

  nextProbeRequestMs = millis();
}

void loop() {
  // echo numbered commands back (the logger's connection check)
  while (echoTail != echoHead && !txBusy) {
    uint16_t s = echoQ[echoTail];
    echoTail = (echoTail + 1) & 31;
    EchoReport rep = {};
    rep.status = makeStatus();
    rep.live[0] = liveT; rep.live[1] = liveRH;
    for (int k = 0; k < 3; k++) rep.live[2 + k] = probeVal[k];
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

  serviceProbes();
  pumpResend();

  if (running && (int32_t)(micros() - nextSampleUs) >= 0) {
    uint8_t k = sampleIdx % PER_PACKET;
    readBme(tempBuf[k], rhBuf[k]);
    if (isnan(tempBuf[k]) || isnan(rhBuf[k])) errBits = 1;
    liveT = tempBuf[k]; liveRH = rhBuf[k];
    sampleIdx++;
    nextSampleUs += SAMPLE_US;
    if (sampleIdx % PER_PACKET == 0) buildAndQueuePacket(sampleIdx / PER_PACKET - 1);
    if (sampleIdx >= (uint32_t)PACKETS * PER_PACKET) {
      running = false;
      Serial.printf("DONE,%d,trial%u,packets%lu,ok%lu,fail%lu,probe_fails_A%u_B%u_C%u\n", NODE_ID, trialId, (unsigned long)sentTotal, (unsigned long)okCount, (unsigned long)failCount, probeFails[0], probeFails[1], probeFails[2]);
    }
  }

  if (!running) {
    tryBme();
    static uint32_t lastReadMs = 0;
    if (millis() - lastReadMs >= 500) { lastReadMs = millis(); readBme(liveT, liveRH); }  // keeps the live view fresh
    if (millis() - lastLiveMs >= 2000) {  // bench check: what the sensors read right now
      lastLiveMs = millis();
      Serial.printf("LIVE,T%.2f,RH%.1f,A%.2f,B%.2f,C%.2f,bme%d\n", liveT, liveRH, probeVal[0], probeVal[1], probeVal[2], bmeReady);
    }
  }

  if (millis() - lastStatMs >= 5000) {
    lastStatMs = millis();
    Serial.printf("RESEND,%d,waiting%u,resent%lu,dropped%lu\n", NODE_ID, pCount, (unsigned long)resent, (unsigned long)overflow);
    Serial.printf("STAT,%d,ms%lu,packets%lu,ok%lu,fail%lu,ignoredSTART%lu\n", NODE_ID, (unsigned long)lastStatMs, (unsigned long)sentTotal, (unsigned long)okCount, (unsigned long)failCount, (unsigned long)ignoredStarts);
  }
}
