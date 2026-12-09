# Plan: Receiver and simultaneous data collection

Date: 2026-12-07. Status: design only; no code written. Items marked **TBD** need a decision or a bench test.

## Goal

Record one 60-s trial from the Ambient, Current, Vibration and Airflow nodes at the same time, through one receiver, into CSV files on a laptop. No database for now. No Wi-Fi router or internet needed.

## Files to create (only when the researchers ask)

| Path | Contents |
|---|---|
| `codes/experiment/receiver_node/receiver_node.ino` | Receiver |
| `codes/experiment/vibration_node/vibration_node.ino` | MPU6050 node |
| `codes/experiment/ambient_node/ambient_node.ino` | BME280 and three DS18B20 probes |
| `codes/experiment/current_node/current_node.ino` | SCT-013 node |
| `codes/experiment/airflow_node/airflow_node.ino` | Airflow node |
| `codes/experiment/logger/trial_logger.py` | Laptop logger |
| `experiment/data/` | Trial output (proposed location) |

Each sketch folder has its own vendored `libraries/`. `codes/prototyping/` and `codes/testing/` are reference only.

## Constraints

- ESP32-C3, ESP32 Arduino core 3.x, Serial 115200.
- ESP-NOW packets of at most 250 bytes.
- All boards on one fixed channel (proposed: 1), set explicitly; Wi-Fi power save off.
- Vibration: 100 Hz on a fixed 10 ms timer, ±4 g, `MPU6050_BAND_44_HZ`.
- Other channels: 10 Hz. Probe rate **TBD** (about 1 Hz at 12-bit, or 10 Hz at 9-bit).
- No barometric pressure, voltage or power in any payload.
- The receive callback only copies the packet into a queue. A queue is required because four nodes can arrive close together.

## Messages

| Message | Direction | Purpose |
|---|---|---|
| STATUS | node → receiver, every 1 s while idle | Node is on and its sensor reads |
| START (trial_id) | receiver → each node | Begin a 60-s recording |
| DATA | node → receiver | A batch of samples |
| END (trial_id, packets made) | node → receiver | Node finished |
| ABORT | receiver → each node | Cancel the trial |

A node ignores a repeated START with the same trial_id.

## Packet header (12 bytes, packed)

| Field | Type |
|---|---|
| version | uint8 |
| msg_type | uint8 |
| node_id (1 ambient, 2 current, 3 vibration, 4 airflow) | uint8 |
| flags (sensor error bits) | uint8 |
| trial_id | uint16 |
| seq | uint16 |
| t_first_ms (first sample, ms since START) | uint32 |

A one-byte sample count follows. The struct definition must be identical in all sketches.

## DATA payloads

| Node | Content per packet | Packets per trial |
|---|---|---|
| Vibration | 25 × (ax, ay, az) as int16 raw counts | 240 |
| Ambient | 10 × (temperature, RH) floats, plus latest probe values and their time | 60 |
| Current | 10 × RMS current floats (one per 100 ms) | 60 |
| Airflow | 10 × airflow floats | 60 |

Offsets and calibration equations are applied on the laptop, so the saved data stay raw. Vibration at ±4 g is 8192 counts per g.

## Receiver

- Forwards each packet to USB serial as one text line.
- Passes START and ABORT from the laptop to the nodes.
- Does no filtering, features or storage.

## Laptop logger

- Checks that all four nodes report STATUS before allowing a start.
- Asks for the trial details: unit_id, unit_type, visit_id, phase, fault_type, pair_id, location, setpoint_meta, room_air_speed, room_air_speed_method.
- Sends START, collects lines, removes duplicates by (node_id, trial_id, seq).
- Writes one folder per trial: `vibration.csv`, `ambient.csv`, `probes.csv`, `current.csv`, `airflow.csv`, `metadata.json`.
- Prints expected and received packets per node and marks the trial complete or incomplete. Never overwrites an existing trial folder.
- Acceptance rule: proposed, repeat the trial if any packet is missing (**TBD** after loss tests).

## Build order and done criteria

1. **Vibration, receiver, logger.** Done: ten 60-s trials, each 6,000 samples, no missing packets, sample interval close to 10 ms.
2. **Add ambient, current, airflow**, one at a time. Done: each passes its own ten trials.
3. **All four together at field positions** (airflow node 3 m out). Done: ten trials with complete files.
4. **Timing check.** Give all nodes a common visible event or compare their START reception times; record the difference. Target: under 50 ms (proposed).
5. **Defense extras** (live display, live score). Only after data collection works.

## Open items

- Probe sampling rate and resolution.
- Airflow sensor: ZTS-3000-FSJT-V05 (ready-made, always used). Circuit (from `documents/draft/03_Chapter_3_1_10_5_Airflow_Sensor_Validation.docx`): sensor on its own 12 V DC supply from an outlet; ESP32-C3 on a 3.7 V lithium cell at its 5V pin; signal through two 10 kΩ resistors (half at the pin); grounds joined; 12 V never connected to the ESP32-C3; ADC1 pin (**TBD**). For a 0–30 m/s unit (confirm on the label), airspeed in m/s = 12 × pin volts.
- SCT-013: the circuit and RMS method are already set in the draft's SCT-013 validation procedure (built-in burden, mid-range bias, ADC1, at least 1 kHz, RMS over 100 ms); use them. Only the ADC pin is to be confirmed (draft: GPIO1).
- Board MAC addresses.
- Database choice (deferred).
