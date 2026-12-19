// Vibration node (node 3): MPU6500 accelerometer at 100 Hz, raw counts, sent by ESP-NOW.
// Plan: documents/plans/2026-12-18_vibration_node_firmware.md
// ESP32-C3 Super Mini, ESP32 core 3.x, USB CDC On Boot: Enabled, Serial 115200.
//
// Wiring: MPU6500 at 0x68 (SDA GPIO8, SCL GPIO9, AD0 to GND).
// Needs the libraries in codes/experiment/libraries (Adafruit MPU6050 with the 0x70 patch, Unified Sensor, BusIO).
//
// Settings are the SAME as mpu6050_offset (so its offsets stay valid): +-4 g, accelerometer low-pass about 41 Hz
// (ACCEL_CONFIG2 = 0x03). Mount: +X up, +Z outward, +Y front; the chip's X and Y read opposite, so they are
// multiplied by -1 here, as in the offset sketch.
//
// After START: 6,000 readings at 100 Hz (reading k at START + k x 10 ms), 25 per packet, 240 packets.
// Values are RAW int16 counts (8192 per g): no offset removed. The laptop applies the offsets later.
//
// Packet (163 bytes): 13-byte header (espnow_proto.h; flags bit 0 = an I2C read failed in this packet),
// then 25 x (ax, ay, az) as int16.

#include <WiFi.h>
#include <Wire.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include "espnow_proto.h"

// ======================= SETTINGS =======================
#define NODE_ID 3
#define CHANNEL 1  // same on every board
static const uint8_t RECEIVER_MAC[6] = {0x48, 0xF6, 0xEE, 0x11, 0xF2, 0x6C};  // board R (from its "BOOT,R,<mac>" line)

#define LONG_RANGE 1                // same value on R and the nodes (T3)
#define TX_POWER WIFI_POWER_8_5dBm  // used since T1
#define RESEND_SLOTS 128            // packets held while waiting for the receiver (32 s of data at 4 packets/s)
#define RESEND_DELAY_MS 100

constexpr uint8_t MPU_ADDR = 0x68;
constexpr uint8_t SDA_PIN = 8, SCL_PIN = 9;
constexpr uint8_t REG_ACCEL_XOUT_H = 0x3B;
constexpr uint8_t REG_WHO_AM_I = 0x75;
constexpr uint8_t REG_ACCEL_CONFIG2 = 0x1D;
constexpr uint8_t ACCEL_DLPF_41HZ = 0x03;
constexpr uint8_t MPU6500_ID = 0x70;
constexpr int32_t SIGN_X = -1, SIGN_Y = -1;  // chip X and Y read opposite to the paper's frame

constexpr uint32_t SAMPLE_US = 10000;  // 100 Hz
constexpr uint8_t PER_PACKET = 25;
constexpr uint16_t PACKETS = 240;      // 60 s
// ========================================================

Adafruit_MPU6050 mpu;
static bool mpuReady = false;

// trial state
static bool running = false;
static volatile bool startReq = false, abortReq = false;
static volatile uint16_t startTrialReq = 0;
static volatile uint32_t startRxUs = 0;
static uint16_t trialId = 0;
static uint16_t lastStartTrial = 0xFFFF;  // trial id of the last START accepted
static uint16_t acked = 0;                // data packets acknowledged by the receiver in this trial
static uint32_t t0Ms = 0, sampleIdx = 0, nextSampleUs = 0, maxLateUs = 0;
static int16_t buf3[PER_PACKET][3];
static int16_t last3[3] = {0, 0, 0};      // latest reading, also for the live view
static uint8_t errBits = 0;
static uint32_t ignoredStarts = 0, sentTotal = 0, okCount = 0, failCount = 0, lastStatMs = 0, lastLiveMs = 0, readFails = 0;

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

// ---------------------------------------------------------------- MPU6500
static uint8_t readReg(uint8_t reg) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom(MPU_ADDR, (uint8_t)1);
  return Wire.available() ? Wire.read() : 0;
}

// The MPU6500 filters the accelerometer through ACCEL_CONFIG2, which the Adafruit library does not set.
static bool setAccelFilter() {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(REG_ACCEL_CONFIG2);
  Wire.write(ACCEL_DLPF_41HZ);
  if (Wire.endTransmission() != 0) return false;
  return readReg(REG_ACCEL_CONFIG2) == ACCEL_DLPF_41HZ;
}

static void tryMpu() {
  if (mpuReady) return;
  Wire.beginTransmission(MPU_ADDR);
  if (Wire.endTransmission() != 0) return;
  if (!mpu.begin(MPU_ADDR, &Wire)) return;
  mpu.setAccelerometerRange(MPU6050_RANGE_4_G);  // 8192 counts per g
  uint8_t who = readReg(REG_WHO_AM_I);
  mpuReady = (who == MPU6500_ID) && setAccelFilter();
  Serial.printf("MPU,who0x%02X,filter%s,ready%d\n", who, mpuReady ? "0x03" : "NOT SET", mpuReady);
}

static int16_t clamp16(int32_t v) { return v > 32767 ? 32767 : (v < -32768 ? -32768 : (int16_t)v); }

// Reads ax, ay, az raw counts in the paper's frame. False if the read failed (last3 is kept).
static bool readAccel(int16_t out[3]) {
  if (!mpuReady) return false;
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(REG_ACCEL_XOUT_H);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(MPU_ADDR, (uint8_t)6) != 6) return false;
  int16_t r[3];
  for (int k = 0; k < 3; k++) { uint8_t hi = Wire.read(); uint8_t lo = Wire.read(); r[k] = (int16_t)((hi << 8) | lo); }
  out[0] = clamp16(SIGN_X * (int32_t)r[0]);
  out[1] = clamp16(SIGN_Y * (int32_t)r[1]);
  out[2] = r[2];
  return true;
}

// ---------------------------------------------------------------- trial
static void buildAndQueuePacket(uint16_t seq) {
  PacketHeader *h = (PacketHeader *)buf;
  h->version = PROTO_VERSION; h->msg_type = MSG_DATA; h->node_id = NODE_ID;
  h->flags = errBits;
  h->trial_id = trialId; h->seq = seq;
  h->t_first_ms = (uint32_t)seq * PER_PACKET * (SAMPLE_US / 1000);  // scheduled time of the first reading
  h->count = PER_PACKET;
  memcpy(buf + HEADER_SIZE, buf3, sizeof(buf3));
  queueData(buf, HEADER_SIZE + sizeof(buf3));
  sentTotal++;
  errBits = 0;
}

static void beginTrial(uint16_t trial) {
  trialId = trial; lastStartTrial = trial; sampleIdx = 0; sentTotal = 0; acked = 0; errBits = 0; maxLateUs = 0; readFails = 0;
  pHead = pCount = 0; inflightData = false; attempts = 0;  // a new trial starts with an empty queue
  t0Ms = millis();
  nextSampleUs = micros();  // reading 0 is taken at START
  running = true;
}

void setup() {
  Serial.begin(115200);
  uint32_t w = millis();
  while (!Serial && millis() - w < 2000) delay(10);

  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(400000);
  tryMpu();

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_ps(WIFI_PS_NONE);
  esp_wifi_set_channel(CHANNEL, WIFI_SECOND_CHAN_NONE);
#if LONG_RANGE
  if (esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR) != ESP_OK) Serial.println("ERR,long-range protocol not set");
#endif
  WiFi.setTxPower(TX_POWER);

  Serial.printf("BOOT,%d,%s,ch%d,mpu%d,lr%d\n", NODE_ID, WiFi.macAddress().c_str(), CHANNEL, mpuReady, LONG_RANGE);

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
}

void loop() {
  // sampling comes first, so the 10 ms timer is disturbed as little as possible
  while (running && (int32_t)(micros() - nextSampleUs) >= 0) {
    uint32_t late = micros() - nextSampleUs;
    if (late > maxLateUs) maxLateUs = late;
    uint8_t k = sampleIdx % PER_PACKET;
    int16_t v[3];
    bool got = readAccel(v) || readAccel(v);  // one retry before counting a failure
    if (got) { last3[0] = v[0]; last3[1] = v[1]; last3[2] = v[2]; }
    else { errBits = 1; readFails++; }  // keep the previous reading and flag it
    buf3[k][0] = last3[0]; buf3[k][1] = last3[1]; buf3[k][2] = last3[2];
    sampleIdx++;
    nextSampleUs += SAMPLE_US;
    if (sampleIdx % PER_PACKET == 0) buildAndQueuePacket(sampleIdx / PER_PACKET - 1);
    if (sampleIdx >= (uint32_t)PACKETS * PER_PACKET) {
      running = false;
      Serial.printf("DONE,%d,trial%u,packets%lu,ok%lu,fail%lu,max_late_us%lu,read_fails%lu\n", NODE_ID, trialId, (unsigned long)sentTotal,
                    (unsigned long)okCount, (unsigned long)failCount, (unsigned long)maxLateUs, (unsigned long)readFails);
    }
  }

  // echo numbered commands back (the logger's connection check and live view)
  while (echoTail != echoHead && !txBusy) {
    uint16_t s = echoQ[echoTail];
    echoTail = (echoTail + 1) & 31;
    EchoReport rep = {};
    rep.status = makeStatus();
    for (int k = 0; k < 3; k++) rep.live[k] = last3[k];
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

  if (!running) {
    tryMpu();
    static uint32_t lastReadMs = 0;
    if (millis() - lastReadMs >= 100) {  // keeps the live view fresh
      lastReadMs = millis();
      int16_t v[3];
      if (readAccel(v)) { last3[0] = v[0]; last3[1] = v[1]; last3[2] = v[2]; }
    }
    if (millis() - lastLiveMs >= 2000) {  // bench check: what the sensor reads right now
      lastLiveMs = millis();
      Serial.printf("LIVE,ax%d,ay%d,az%d,g_x%.3f,mpu%d\n", last3[0], last3[1], last3[2], last3[0] / 8192.0f, mpuReady);
    }
  }

  if (millis() - lastStatMs >= 5000) {
    lastStatMs = millis();
    Serial.printf("RESEND,%d,waiting%u,resent%lu,dropped%lu\n", NODE_ID, pCount, (unsigned long)resent, (unsigned long)overflow);
    Serial.printf("STAT,%d,ms%lu,packets%lu,ok%lu,fail%lu,ignoredSTART%lu\n", NODE_ID, (unsigned long)lastStatMs, (unsigned long)sentTotal, (unsigned long)okCount, (unsigned long)failCount, (unsigned long)ignoredStarts);
  }
}
