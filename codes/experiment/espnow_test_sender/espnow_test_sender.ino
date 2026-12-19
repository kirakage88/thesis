// ESP-NOW test sender (throwaway). Flash on boards 1 to 4 (Ambient, Current, Vibration, Airflow).
// Plan: documents/plans/2026-12-16_espnow_tests.md. Procedures: calibration/espnow/.
// ESP32 Arduino core 3.x, ESP32-C3 Super Mini, USB CDC On Boot: Enabled, Serial 115200.
//
// Change ONLY the SETTINGS block, then flash. Never connects to a Wi-Fi network.

#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include "espnow_proto.h"

// ======================= SETTINGS =======================
#define NODE_ID 0  // 0 = pick by this board's MAC (table below); 1 ambient, 2 current, 3 vibration, 4 airflow to force
#define CHANNEL 1  // same on every board

// MAC address of board R (the receiver). Read it from R's Serial output at boot ("BOOT,R,<mac>").
// The sketch refuses to run until this is set.
static const uint8_t RECEIVER_MAC[6] = {0x48, 0xF6, 0xEE, 0x11, 0xF2, 0x6C};

// What traffic to send:
#define TEST_T1A 0       // T1a: 100-byte packets, 10 per second
#define TEST_PLANNED 1   // T2a/T3/T4: this node's planned packet size and rate
#define TEST_DOUBLE 2    // T2b: planned traffic at twice the packet rate
#define TEST_MAXSIZE 3   // T2c: 250-byte packets, 20 per second
#define TEST_MODE TEST_PLANNED

#define START_MODE 1     // 0 = free-run from boot (T1 to T3); 1 = wait for START from the receiver (T4, T5)
#define TRIAL_SECONDS 60 // START_MODE 1 only: stop after this many seconds (0 = run until ABORT)
#define SEND_DATA 1      // 0 = echo commands only, send no data (T1b)

#define RESEND 1      // 1 = keep each data packet until R acknowledges it, and send it again if not
#define RESEND_SLOTS 64      // packets held while waiting (64 s of data at 1 packet/s); oldest dropped when full
#define RESEND_DELAY_MS 100  // pause after a failed attempt
#define LONG_RANGE 1  // 1 = ESP-NOW long-range mode (T3 test, 2026-12-17); use the same value on R and the nodes
#define TX_POWER WIFI_POWER_8_5dBm  // used since T1 (2026-12-17); comment out for default power
// ========================================================

// Planned traffic per node (fake counters). Packet bytes = 13 header + samples * values * bytesPer.
struct Profile {
  uint8_t samples;   // samples per packet
  uint8_t values;    // values per sample
  uint8_t bytesPer;  // bytes per value (2 or 4)
  uint16_t rateHz;   // samples per second
};
static const Profile PROFILES[4] = {
    {10, 2, 4, 10},   // 1 ambient:   93 bytes, 1 packet/s
    {10, 1, 4, 10},   // 2 current:   53 bytes, 1 packet/s
    {25, 3, 2, 100},  // 3 vibration: 163 bytes, 4 packets/s
    {10, 1, 4, 10},   // 4 airflow:   53 bytes, 1 packet/s
};

// MACs of boards 1 to 4 as read in T1 (used when NODE_ID is 0).
static const uint8_t BOARD_MACS[4][6] = {
    {0xE0, 0x72, 0xA1, 0x72, 0x22, 0x94},  // 1 ambient
    {0xE0, 0x72, 0xA1, 0x6F, 0xF8, 0x6C},  // 2 current
    {0xE0, 0x72, 0xA1, 0x72, 0x29, 0x00},  // 3 vibration
    {0xB8, 0x1F, 0x3F, 0xE4, 0xC7, 0x78},  // 4 airflow
};
static uint8_t nodeId = NODE_ID;

static uint8_t buf[MAX_PACKET];

// traffic parameters derived from TEST_MODE
static uint8_t curSamples, curValues, curBytes;
static uint16_t rateEff;      // effective samples per second
static uint32_t intervalUs;   // time between packets
static size_t fixedTotal = 0; // > 0 = fixed-size test packet of this many bytes

// state
static volatile bool running = false;
static volatile bool startReq = false, abortReq = false;
static volatile uint16_t startTrialReq = 0;
static volatile uint32_t startRxUs = 0;
static uint16_t trialId = 0;
static uint16_t lastStartTrial = 0xFFFF;  // trial id of the last START accepted
static uint16_t acked = 0;                // data packets acknowledged by the receiver in this trial
static uint16_t seq = 0;
static uint32_t sampleIdx = 0;
static uint32_t t0Ms = 0, nextSendUs = 0;
static uint32_t sentTotal = 0, okCount = 0, failCount = 0, ignoredStarts = 0;
static uint32_t lastStatMs = 0;

// echo queue (callback pushes, loop pops)
static volatile uint16_t echoQ[32];
static volatile uint8_t echoHead = 0, echoTail = 0;

// ESP-NOW long-range mode: send to this peer with Espressif's LR modulation (250 kbit/s).
static void useLongRange(const uint8_t *mac) {
#if LONG_RANGE
  esp_now_rate_config_t rc = {};
  rc.phymode = WIFI_PHY_MODE_LR;
  rc.rate = WIFI_PHY_RATE_LORA_250K;
  if (esp_now_set_peer_rate_config(mac, &rc) != ESP_OK) Serial.println("ERR,long-range rate not set");
#endif
}

// One send is outstanding at a time when resending, so the send callback can be matched to it.
static volatile bool txBusy = false, txDone = false, txOkLast = false;
static uint32_t txStartMs = 0;

static void onSent(const wifi_tx_info_t *info, esp_now_send_status_t status) {
  if (status == ESP_NOW_SEND_SUCCESS) okCount++; else failCount++;
  txOkLast = (status == ESP_NOW_SEND_SUCCESS);
  txDone = true;
}

#if RESEND
struct Pending { uint8_t len; uint8_t data[MAX_PACKET]; };
static Pending pend[RESEND_SLOTS];
static uint8_t pHead = 0, pCount = 0;    // oldest packet, number waiting
static bool inflightData = false;        // the outstanding send is the oldest waiting packet
static uint32_t retryAtMs = 0, resent = 0, overflow = 0;
static uint8_t attempts = 0;

static void queueData(const uint8_t *d, size_t len) {
  if (pCount == RESEND_SLOTS) {  // full: drop the oldest
    pHead = (pHead + 1) % RESEND_SLOTS;
    pCount--; overflow++; attempts = 0;
    inflightData = false;        // a pending result no longer refers to a queued packet
  }
  Pending &q = pend[(pHead + pCount) % RESEND_SLOTS];
  q.len = len;
  memcpy(q.data, d, len);
  pCount++;
}

static void pumpResend() {
  if (txBusy) {
    if (!txDone && millis() - txStartMs < 1000) return;  // still waiting for the result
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
#endif

static NodeStatus makeStatus() {
  NodeStatus st = {};
  st.uptime_ms = millis();
  st.last_start_trial = lastStartTrial;
  st.packets_made = sentTotal > 0xFFFF ? 0xFFFF : sentTotal;
  st.packets_acked = acked;
#if RESEND
  st.waiting = pCount;
  st.dropped = overflow > 0xFFFF ? 0xFFFF : overflow;
#endif
  st.send_fail = failCount > 0xFFFF ? 0xFFFF : failCount;
  st.running = running;
  return st;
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

static void sendHeaderOnly(uint8_t type, uint16_t trial, uint16_t s, const uint8_t *extra, size_t extraLen) {
  PacketHeader *h = (PacketHeader *)buf;
  h->version = PROTO_VERSION; h->msg_type = type; h->node_id = nodeId; h->flags = 0;
  h->trial_id = trial; h->seq = s; h->t_first_ms = millis() - t0Ms; h->count = 0;
  if (extra && extraLen) memcpy(buf + HEADER_SIZE, extra, extraLen);
  txDone = false; txStartMs = millis();
  if (esp_now_send(RECEIVER_MAC, buf, HEADER_SIZE + extraLen) == ESP_OK) txBusy = true;
}

static void sendData() {
  PacketHeader *h = (PacketHeader *)buf;
  h->version = PROTO_VERSION; h->msg_type = MSG_DATA; h->node_id = nodeId; h->flags = 0;
  h->trial_id = trialId; h->seq = seq;
  uint32_t nowMs = millis() - t0Ms;
  size_t len;
  if (fixedTotal > 0) {
    h->t_first_ms = nowMs; h->count = 0;
    for (size_t i = HEADER_SIZE; i < fixedTotal; i++) buf[i] = (uint8_t)(seq + i);
    len = fixedTotal;
  } else {
    uint32_t span = (uint32_t)(curSamples - 1) * 1000UL / rateEff;
    h->t_first_ms = (nowMs > span) ? (nowMs - span) : 0;
    h->count = curSamples;
    uint8_t *p = buf + HEADER_SIZE;
    for (uint8_t s = 0; s < curSamples; s++) {
      uint32_t v = sampleIdx + s;  // the "reading" is just the sample counter
      for (uint8_t k = 0; k < curValues; k++) {
        if (curBytes == 2) { uint16_t w = (uint16_t)v; memcpy(p, &w, 2); }
        else { memcpy(p, &v, 4); }
        p += curBytes;
      }
    }
    len = p - buf;
    sampleIdx += curSamples;
  }
#if RESEND
  queueData(buf, len);
#else
  if (esp_now_send(RECEIVER_MAC, buf, len) != ESP_OK) failCount++;
#endif
  sentTotal++;
  seq++;
}

static void beginRun(uint16_t trial) {
  trialId = trial; seq = 0; sampleIdx = 0; sentTotal = 0; acked = 0;
  t0Ms = millis();
  nextSendUs = micros() + intervalUs;
#if RESEND
  pHead = pCount = 0; inflightData = false; attempts = 0;  // a new run starts with an empty queue
#endif
  running = true;
}

static void setupTraffic() {
  const Profile &pr = PROFILES[nodeId - 1];
  curSamples = pr.samples; curValues = pr.values; curBytes = pr.bytesPer; rateEff = pr.rateHz;
#if TEST_MODE == TEST_T1A
  fixedTotal = 100; intervalUs = 100000;
#elif TEST_MODE == TEST_MAXSIZE
  fixedTotal = MAX_PACKET; intervalUs = 50000;
#elif TEST_MODE == TEST_DOUBLE
  rateEff = pr.rateHz * 2;
  intervalUs = (uint32_t)((uint64_t)pr.samples * 1000000ULL / rateEff);
#else
  intervalUs = (uint32_t)((uint64_t)pr.samples * 1000000ULL / rateEff);
#endif
}

void setup() {
  Serial.begin(115200);
  uint32_t w = millis();
  while (!Serial && millis() - w < 2000) delay(10);

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_ps(WIFI_PS_NONE);
  esp_wifi_set_channel(CHANNEL, WIFI_SECOND_CHAN_NONE);
#if LONG_RANGE
  // allow LR as well as normal Wi-Fi, so normal packets can still be received
  if (esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR) != ESP_OK) Serial.println("ERR,long-range protocol not set");
#endif
#ifdef TX_POWER
  WiFi.setTxPower(TX_POWER);
#endif

  uint8_t own[6];
  WiFi.macAddress(own);
  for (int n = 0; nodeId == 0 && n < 4; n++) if (memcmp(own, BOARD_MACS[n], 6) == 0) nodeId = n + 1;
  while (nodeId == 0) { Serial.printf("ERR,unknown board %s: add it to BOARD_MACS or set NODE_ID\n", WiFi.macAddress().c_str()); delay(2000); }

  setupTraffic();
  Serial.printf("BOOT,%d,%s,ch%d,test%d,start%d,pkt_us%u,lr%d\n", nodeId, WiFi.macAddress().c_str(), CHANNEL, TEST_MODE, START_MODE, (unsigned)intervalUs, LONG_RANGE);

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

#if START_MODE == 0
  beginRun(0);
#endif
}

void loop() {
  static const uint8_t zeroMac[6] = {0, 0, 0, 0, 0, 0};
  if (memcmp(RECEIVER_MAC, zeroMac, 6) == 0) {
    Serial.println("ERR,set RECEIVER_MAC in the SETTINGS block, then reflash");
    delay(2000);
    return;
  }

  // echo numbered commands back (T1b)
  while (echoTail != echoHead && !(RESEND && txBusy)) {
    uint16_t s = echoQ[echoTail];
    echoTail = (echoTail + 1) & 31;
    EchoReport rep = {};
    rep.status = makeStatus();
    rep.live[0] = (float)sampleIdx;  // fake data: the latest counter
    sendHeaderOnly(MSG_ECHO, trialId, s, (const uint8_t *)&rep, sizeof(rep));
  }

  if (abortReq) {
    abortReq = false;
    running = false;
    Serial.printf("ABORT,%d,trial%u,sent%lu\n", nodeId, trialId, (unsigned long)sentTotal);
  }

  if (startReq) {
    startReq = false;
    uint32_t rx = startRxUs;
    beginRun(startTrialReq);
    lastStartTrial = trialId;
    sendHeaderOnly(MSG_START_ACK, trialId, 0, (const uint8_t *)&rx, 4);
    Serial.printf("START,%d,trial%u\n", nodeId, trialId);
  }

#if RESEND
  pumpResend();
#endif

#if SEND_DATA
  if (running && (int32_t)(micros() - nextSendUs) >= 0) {
    sendData();
    nextSendUs += intervalUs;
    if ((int32_t)(micros() - nextSendUs) > (int32_t)(5 * intervalUs)) nextSendUs = micros() + intervalUs;  // resync if far behind
  }
#endif

#if START_MODE == 1 && TRIAL_SECONDS > 0
  // stop on the packet count, so the last packet is not cut off by timer rounding
  if (running && sentTotal >= (uint32_t)((uint64_t)TRIAL_SECONDS * 1000000ULL / intervalUs)) {
    running = false;
    Serial.printf("DONE,%d,trial%u,sent%lu,ok%lu,fail%lu\n", nodeId, trialId, (unsigned long)sentTotal, (unsigned long)okCount, (unsigned long)failCount);
  }
#endif

  if (millis() - lastStatMs >= 5000) {
    lastStatMs = millis();
#if RESEND
    Serial.printf("RESEND,%d,waiting%u,resent%lu,dropped%lu\n", nodeId, pCount, (unsigned long)resent, (unsigned long)overflow);
#endif
    Serial.printf("STAT,%d,ms%lu,sent%lu,ok%lu,fail%lu,ignoredSTART%lu\n", nodeId, (unsigned long)lastStatMs, (unsigned long)sentTotal, (unsigned long)okCount, (unsigned long)failCount, (unsigned long)ignoredStarts);
  }
}
