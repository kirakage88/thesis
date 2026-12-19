// Packet format shared by the ESP-NOW test sketches (2026-12-16).
// Keep this file IDENTICAL in espnow_test_sender/, espnow_test_receiver/, ambient_node/, vibration_node/ and airflow_node/.
// Header follows documents/plans/2026-12-07_receiver_data_collection.md (12 bytes) plus a 1-byte sample count.
#pragma once
#include <stdint.h>

#define PROTO_VERSION 1
#define MAX_PACKET 250  // ESP-NOW limit

enum MsgType : uint8_t {
  MSG_DATA = 1,       // node -> receiver: a batch of samples (fake counters in these tests)
  MSG_CMD = 2,        // receiver -> node: numbered command (T1b), node echoes it
  MSG_ECHO = 3,       // node -> receiver: reply to MSG_CMD with the same seq
  MSG_START = 4,      // receiver -> node(s): begin a trial (trial_id)
  MSG_START_ACK = 5,  // node -> receiver: START received; payload = uint32 node micros at reception
  MSG_ABORT = 6       // receiver -> node(s): stop sending
};

struct __attribute__((packed)) PacketHeader {
  uint8_t version;
  uint8_t msg_type;
  uint8_t node_id;     // 1 ambient, 2 current, 3 vibration, 4 airflow; 0 = receiver
  uint8_t flags;       // unused in these tests
  uint16_t trial_id;
  uint16_t seq;        // per node, counts packets from 0 at each START
  uint32_t t_first_ms; // ms since START of the first sample in the packet
  uint8_t count;       // number of samples in the packet (0 for fixed-size test packets)
};

#define HEADER_SIZE (sizeof(PacketHeader))

// What a node reports in the payload of its echo reply (so the logger can tell, after a failed trial,
// whether the node failed to RECEIVE START or failed to SEND its data).
struct __attribute__((packed)) NodeStatus {
  uint32_t uptime_ms;         // since power-up; small = the node restarted
  uint16_t last_start_trial;  // trial id of the last START it accepted (0xFFFF = none since power-up)
  uint16_t packets_made;      // data packets made in the last trial
  uint16_t packets_acked;     // of those, acknowledged by the receiver's radio
  uint16_t waiting;           // packets still waiting to be sent
  uint16_t dropped;           // packets thrown away because the queue was full
  uint16_t send_fail;         // failed send attempts since power-up
  uint8_t running;            // 1 = recording a trial now
  uint8_t reserved;
};

// The payload of a node's echo reply: its status plus its latest readings (raw, uncalibrated), for the logger's
// live view. live[]: ambient = temperature, RH, probe A, B, C; vibration = ax, ay, az (raw counts);
// airflow = m/s; test sketches = the latest counter in live[0]. Unused entries are 0.
struct __attribute__((packed)) EchoReport {
  NodeStatus status;
  float live[6];
};
