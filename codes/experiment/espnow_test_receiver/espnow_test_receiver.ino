// ESP-NOW test receiver (throwaway). Flash on board R only.
// Plan: documents/plans/2026-12-16_espnow_tests.md. Procedures: calibration/espnow/.
// ESP32 Arduino core 3.x, ESP32-C3 Super Mini, USB CDC On Boot: Enabled, Serial 115200.
//
// Prints one text line per packet over USB. Never connects to a Wi-Fi network.
//
// Output lines (CSV):
//   D,node,trial,seq,arrival_us,rssi,len,t_first_ms,count[,payload_hex]   data packet
//   E,node,seq,arrival_us,rssi,rtt_us[,status_hex]            echo of a numbered command (T1b); status_hex = NodeStatus
//   A,node,trial,arrival_us,rssi,node_us                      START acknowledgement (T4b)
//   N,node,rx,missing,dup,out_of_order,rssi_avg,rssi_min,rssi_max   per-node summary every 5 s
//   Q,ms,queue_high_water,queue_drops                         receiver queue health every 5 s
//   TX,...  BOOT,...  ERR,...                                  events
//
// Commands typed over Serial (end with Enter):
//   c <node> <n>   send n numbered commands (10 per second) to node 1..4; the node echoes each (T1b)
//   s <trial>      send START with this trial id (to all nodes)
//   a              send ABORT to all nodes
//   r              reset the per-node counters
//   h              print the settings

#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include "espnow_proto.h"

// ======================= SETTINGS =======================
#define CHANNEL 1  // same on every board
#define LONG_RANGE 1  // 1 = ESP-NOW long-range mode (T3 test, 2026-12-17); use the same value on R and the nodes

// MAC addresses of boards 1 to 4 (from each node's "BOOT,<node>,<mac>" line). Needed for the c command,
// and for START/ABORT when START_BROADCAST is 0. A row of zeros = unknown node.
static const uint8_t NODE_MACS[5][6] = {
    {0, 0, 0, 0, 0, 0},  // (index 0 unused)
    {0xE0, 0x72, 0xA1, 0x72, 0x22, 0x94},  // 1 ambient
    {0xE0, 0x72, 0xA1, 0x6F, 0xF8, 0x6C},  // 2 current
    {0xE0, 0x72, 0xA1, 0x72, 0x29, 0x00},  // 3 vibration
    {0xB8, 0x1F, 0x3F, 0xE4, 0xC7, 0x78},  // 4 airflow
};

#define START_BROADCAST 1  // 1 = one broadcast START/ABORT reaches all nodes at the same instant (no retries); 0 = one unicast per node
#define QUEUE_LEN 64
#define PRINT_PAYLOAD 1  // 1 = end each D line with the payload in hex (needed by trial_logger.py, T4)

// #define TX_POWER WIFI_POWER_19_5dBm  // uncomment only for the T3 transmit-power test
// ========================================================

static const uint8_t BCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

struct RxItem {
  uint8_t mac[6];
  int8_t rssi;
  uint8_t len;
  uint32_t arrival_us;
  uint8_t data[MAX_PACKET];
};

static QueueHandle_t q;
static volatile uint32_t qDrops = 0, qHigh = 0;

// per-node counters (DATA packets)
struct NodeStat {
  uint32_t rx, miss, dup, ooo;
  bool have;
  uint16_t last;
  int32_t rssiSum;
  int8_t rssiMin, rssiMax;
};
static NodeStat st[5];

// numbered command stream (T1b)
static uint32_t cmdSentUs[5][1024];
static uint8_t cmdNode = 0;
static uint16_t cmdSeq = 0, cmdLeft = 0;
static uint32_t nextCmdMs = 0;

static uint32_t lastStatMs = 0;

// Keep the callback minimal: copy the packet into the queue and return.
static void onRecv(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  RxItem it;
  memcpy(it.mac, info->src_addr, 6);
  it.rssi = info->rx_ctrl->rssi;
  it.arrival_us = micros();
  it.len = len > MAX_PACKET ? MAX_PACKET : len;
  memcpy(it.data, data, it.len);
  if (xQueueSend(q, &it, 0) != pdTRUE) {
    qDrops = qDrops + 1;
  } else {
    uint32_t n = uxQueueMessagesWaiting(q);
    if (n > qHigh) qHigh = n;
  }
}

// Send results of R's own packets (commands, START, ABORT). "ok" = the node acknowledged the unicast.
static volatile uint32_t txOk = 0, txFail = 0, txErr = 0;
static void onSent(const wifi_tx_info_t *info, esp_now_send_status_t status) {
  if (status == ESP_NOW_SEND_SUCCESS) txOk++; else txFail++;
}

static bool macKnown(const uint8_t *m) {
  for (int i = 0; i < 6; i++) if (m[i]) return true;
  return false;
}

// ESP-NOW long-range mode: send to this peer with Espressif's LR modulation (250 kbit/s).
static void useLongRange(const uint8_t *mac) {
#if LONG_RANGE
  esp_now_rate_config_t rc = {};
  rc.phymode = WIFI_PHY_MODE_LR;
  rc.rate = WIFI_PHY_RATE_LORA_250K;
  if (esp_now_set_peer_rate_config(mac, &rc) != ESP_OK) Serial.println("ERR,long-range rate not set");
#endif
}

static void addPeer(const uint8_t *mac) {
  esp_now_peer_info_t p = {};
  memcpy(p.peer_addr, mac, 6);
  p.channel = CHANNEL;
  p.ifidx = WIFI_IF_STA;
  p.encrypt = false;
  esp_now_add_peer(&p);
  useLongRange(mac);
}

static void sendHeader(const uint8_t *mac, uint8_t type, uint16_t trial, uint16_t seq) {
  PacketHeader h;
  h.version = PROTO_VERSION; h.msg_type = type; h.node_id = 0; h.flags = 0;
  h.trial_id = trial; h.seq = seq; h.t_first_ms = millis(); h.count = 0;
  if (esp_now_send(mac, (const uint8_t *)&h, HEADER_SIZE) != ESP_OK) txErr++;
}

static void sendToAll(uint8_t type, uint16_t trial) {
  uint32_t t = micros();
#if START_BROADCAST
  sendHeader(BCAST, type, trial, 0);
#else
  for (int n = 1; n <= 4; n++) if (macKnown(NODE_MACS[n])) sendHeader(NODE_MACS[n], type, trial, 0);
#endif
  Serial.printf("TX,%s,trial%u,us%lu\n", type == MSG_START ? "START" : "ABORT", trial, (unsigned long)t);
}

static void resetStats() {
  memset(st, 0, sizeof(st));
  for (int i = 0; i < 5; i++) { st[i].rssiMin = 127; st[i].rssiMax = -128; }
  qDrops = 0; qHigh = 0;
}

static void handleItem(const RxItem &it) {
  if (it.len < (int)HEADER_SIZE) return;
  const PacketHeader *h = (const PacketHeader *)it.data;
  if (h->version != PROTO_VERSION || h->node_id < 1 || h->node_id > 4) return;
  uint8_t n = h->node_id;

  if (h->msg_type == MSG_DATA) {
    NodeStat &s = st[n];
    if (s.have) {
      uint16_t d = (uint16_t)(h->seq - s.last);
      if (d == 0) s.dup++;
      else if (d == 1) { s.rx++; s.last = h->seq; }
      else if (d < 32768) { s.miss += d - 1; s.rx++; s.last = h->seq; }
      else s.ooo++;  // an older packet arrived late; it fills a gap counted as missing earlier
    } else { s.have = true; s.last = h->seq; s.rx++; }
    s.rssiSum += it.rssi;
    if (it.rssi < s.rssiMin) s.rssiMin = it.rssi;
    if (it.rssi > s.rssiMax) s.rssiMax = it.rssi;
    Serial.printf("D,%u,%u,%u,%lu,%d,%u,%lu,%u", n, h->trial_id, h->seq, (unsigned long)it.arrival_us, it.rssi, it.len, (unsigned long)h->t_first_ms, h->count);
#if PRINT_PAYLOAD
    Serial.print(',');
    for (int i = HEADER_SIZE; i < it.len; i++) Serial.printf("%02x", it.data[i]);
#endif
    Serial.println();
  } else if (h->msg_type == MSG_ECHO) {
    uint32_t rtt = it.arrival_us - cmdSentUs[n][h->seq & 1023];
    Serial.printf("E,%u,%u,%lu,%d,%lu", n, h->seq, (unsigned long)it.arrival_us, it.rssi, (unsigned long)rtt);
    if (it.len > (int)HEADER_SIZE) {  // the node's status report, in hex
      Serial.print(',');
      for (int i = HEADER_SIZE; i < it.len; i++) Serial.printf("%02x", it.data[i]);
    }
    Serial.println();
  } else if (h->msg_type == MSG_START_ACK && it.len >= (int)HEADER_SIZE + 4) {
    uint32_t nodeUs;
    memcpy(&nodeUs, it.data + HEADER_SIZE, 4);
    Serial.printf("A,%u,%u,%lu,%d,%lu\n", n, h->trial_id, (unsigned long)it.arrival_us, it.rssi, (unsigned long)nodeUs);
  }
}

static void printSettings() {
  Serial.printf("BOOT,R,%s,ch%d,start_bcast%d,queue%d,lr%d\n", WiFi.macAddress().c_str(), CHANNEL, START_BROADCAST, QUEUE_LEN, LONG_RANGE);
  for (int n = 1; n <= 4; n++)
    Serial.printf("# node%d mac %s\n", n, macKnown(NODE_MACS[n]) ? "set" : "NOT SET (c command and unicast START unavailable)");
}

static void handleCmd(char *line) {
  int node, n, trial;
  if (sscanf(line, "c %d %d", &node, &n) == 2) {
    if (node < 1 || node > 4 || !macKnown(NODE_MACS[node])) { Serial.println("ERR,node MAC not set"); return; }
    cmdNode = node; cmdSeq = 0; cmdLeft = n; nextCmdMs = millis();
    Serial.printf("TX,CMD_STREAM,node%d,n%d\n", node, n);
  } else if (sscanf(line, "s %d", &trial) == 1) {
    sendToAll(MSG_START, (uint16_t)trial);
  } else if (line[0] == 'a') {
    sendToAll(MSG_ABORT, 0);
  } else if (line[0] == 'r') {
    resetStats();
    Serial.println("TX,RESET");
  } else if (line[0] == 'h') {
    printSettings();
  } else {
    Serial.println("ERR,unknown command (c <node> <n> | s <trial> | a | r | h)");
  }
}

static void pollSerial() {
  static char buf[32];
  static uint8_t len = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (len) { buf[len] = 0; handleCmd(buf); len = 0; }
    } else if (len < sizeof(buf) - 1) buf[len++] = c;
  }
}

static void printSummary() {
  for (int n = 1; n <= 4; n++) {
    NodeStat &s = st[n];
    if (!s.rx) continue;
    Serial.printf("N,%d,%lu,%lu,%lu,%lu,%ld,%d,%d\n", n, (unsigned long)s.rx, (unsigned long)s.miss, (unsigned long)s.dup, (unsigned long)s.ooo,
                  (long)(s.rssiSum / (int32_t)s.rx), s.rssiMin, s.rssiMax);
  }
  Serial.printf("TX,SENT,ok%lu,fail%lu,err%lu\n", (unsigned long)txOk, (unsigned long)txFail, (unsigned long)txErr);
  Serial.printf("Q,%lu,%lu,%lu\n", (unsigned long)millis(), (unsigned long)qHigh, (unsigned long)qDrops);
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

  q = xQueueCreate(QUEUE_LEN, sizeof(RxItem));
  resetStats();
  printSettings();

  if (esp_now_init() != ESP_OK) { Serial.println("ERR,esp_now_init failed"); while (true) delay(1000); }
  esp_now_register_recv_cb(onRecv);
  esp_now_register_send_cb(onSent);
  addPeer(BCAST);
  for (int n = 1; n <= 4; n++) if (macKnown(NODE_MACS[n])) addPeer(NODE_MACS[n]);
  Serial.println("# D,node,trial,seq,arrival_us,rssi,len,t_first_ms,count");
}

void loop() {
  pollSerial();

  static RxItem it;
  while (xQueueReceive(q, &it, 0) == pdTRUE) handleItem(it);

  if (cmdLeft > 0 && millis() >= nextCmdMs) {
    cmdSentUs[cmdNode][cmdSeq & 1023] = micros();
    sendHeader(NODE_MACS[cmdNode], MSG_CMD, 0, cmdSeq);
    cmdSeq++; cmdLeft--; nextCmdMs += 100;
    if (cmdLeft == 0) Serial.printf("TX,CMD_DONE,node%d\n", cmdNode);
  }

  if (millis() - lastStatMs >= 5000) {
    lastStatMs = millis();
    printSummary();
  }
}
