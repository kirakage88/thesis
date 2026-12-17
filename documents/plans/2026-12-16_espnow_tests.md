# Plan: ESP-NOW tests (per board, range, and multi-rate collection into one line) (2026-12-16)

**Status:** test plan only. No code written; no sketches created. It expands "Step 0" of `documents/plans/2026-12-15_receiver_logger_and_dashboard.md` and uses the packet design of `documents/plans/2026-12-07_receiver_data_collection.md`. Items marked **TBD** need a decision.

**Update 2026-12-17 (researcher):** each test is cut to about 15 minutes of runs. The durations and counts in `calibration/espnow/` now replace the ones below. A zero-loss 60-s run of 600 packets only shows loss below about 0.5 %, and the 10-minute T5a run does not show hour-long or low-battery behaviour.

## What the tests must answer

1. Does every ESP32-C3 board work as a sender and as a receiver of commands, and is any board's antenna worse than the others?
2. Does the link hold at the real positions (especially the current node at the electrical panel)?
3. When four nodes send at different rates at once, does everything arrive, and can it be aligned into one line of data per time step?

Each test ends with a pass/fail and a decision it feeds (see the last table).

## Common setup

- **Boards:** ESP32-C3 Super Mini × 5 (receiver + Ambient, Current, Vibration, Airflow). Label each board (R, 1 to 4) and read its MAC with `WiFi.macAddress()`. Keep a spare if one exists.
- **Firmware:** throwaway test sketches only (proposed folder `codes/experiment/espnow_test/`, one sender and one receiver sketch, each with a short list of settings at the top). They use the real packet header (version, msg_type, node_id, flags, trial_id, seq, t_first_ms) so the later logger can parse the same lines. No sensor is needed for T1 to T3; T4 uses fake data first, then the real sensors.
- **Radio settings, on every board:** station mode, never connected to a network, fixed channel (start with 1), Wi-Fi power save off, default transmit power unless a test changes it. Core 3.x.
- **Receiver:** callback only queues the packet; `loop()` prints one text line per packet over USB (with RSSI, the node id, seq, arrival time in microseconds). No parsing in the callback.
- **Capture:** the laptop runs a short Python script (or the first version of the logger) that reads the serial lines, counts missing sequence numbers per node, and saves a CSV per test to `calibration/espnow/results_20261216/`. Never put these in `documents/notes/`.
- **Record for every run:** date and time, board ids, positions, channel, packet size, rate, duration, RSSI mean/min/max, packets sent, packets received, missing, duplicates, out-of-order, sender-side send-callback failures.
- **Before starting:** scan the 2.4 GHz band with a phone or the receiver (list nearby networks and channels). Note which channels are busiest at the test site and time of day.

## T1. Board check (every board, one at a time)

Purpose: find a dead board or a weak antenna before any placement test.

- **T1a, sender to receiver.** Each board in turn is the sender; board R is the receiver. 0.5 m apart, line of sight, 10 packets per second for 2 minutes (1,200 packets) with a 100-byte payload.
- **T1b, receiver to node (commands).** R sends 1,000 numbered commands at 10 per second; the node replies with an echo containing the same number. Count missing in each direction and the round-trip time.
- **T1c, role swap.** Repeat T1a with a good node's board as the receiver and R as a sender, to separate a bad receiver board from a bad sender board.
- **Pass:** 0 missing in both directions; round trip well under 50 ms (**proposed**, measure first). Every board's mean RSSI within about 6 dB of the others at the same position.
- **Fail:** a board more than about 10 dB below the others, or any loss: reseat, check the antenna area (no metal, no battery over it), retest; if still bad, give that board a less critical role (the ambient node) or replace it.
- **Output:** a table of board id, MAC, RSSI, loss, round trip. The MAC list goes into the receiver sketch's node table.

## T2. Load and packet size (still at 0.5 m)

Purpose: confirm the planned traffic fits before range matters.

- **T2a, planned traffic.** All four node boards send together to R for 10 minutes at the planned rates, using fake payloads of the planned sizes:
  - vibration: 25 samples × 3 axes as int16 plus header, about 163 bytes, 4 packets per second
  - ambient, current, airflow: 10 values per packet, 1 packet per second each, a payload of about 60 bytes; plus a 1 Hz probe packet if probes are sent separately (**TBD**)
- **T2b, double load.** Same, at twice the packet rate (a safety margin), for 5 minutes.
- **T2c, maximum size.** One node sends 250-byte packets at 20 per second for 2 minutes, to confirm the limit works.
- **Pass:** 0 missing at the planned rate; at double rate, loss under 0.1 % (**proposed**). USB serial keeps up (no lost lines at the laptop).
- **Check:** the receiver queue depth never fills (print the high-water mark). If it does, enlarge it or lower the print volume.

## T3. Range and placement

Purpose: find the margin at each real position and the effect of obstacles.

**Fixed positions, 5 minutes each, planned traffic from one board at a time (and then all four at once at the end):**

| Position | Receiver at | Sender at | Notes |
|---|---|---|---|
| P1 current node | the laptop spot | electrical panel, node outside the metal box | repeat with the node inside a spare closed metal box (never the live panel), door closed and open |
| P2 vibration node | the laptop spot | on the right side of the indoor unit, in its enclosure with battery | the unit's metal casing is the obstacle |
| P3 airflow node | the laptop spot | 3 m straight out from the louver | line of sight |
| P4 ambient node | the laptop spot | its field position | |

For each: record RSSI mean/min, missing packets, and send failures. Repeat P1 and P2 with the node's antenna facing a different way (rotated 90°), and with a person standing between the node and the receiver.

**Inside and outside the room:** one node with planned traffic, 5 minutes each: inside the room (the farthest point from the receiver, line of sight), and outside the room at least 20 m from the receiver with walls and a closed door between them. This gives the spare margin beyond the real positions.

**Channel check at the worst position:** 5 minutes each on channels 1, 6 and 11 (and the least busy channel from the scan), during the time of day when the site is busiest. Pick the channel with the fewest missing packets and the least interference.

**Transmit power (only if a position fails):** repeat that position with `WiFi.setTxPower()` raised, and report the change.

- **Pass:** at every real position, RSSI better than about −80 dBm and 0 missing packets over 5 minutes, and the outside-the-room run (at least 20 m) also better than about −80 dBm with 0 missing, as proof of spare margin (**proposed**).
- **If P1 fails:** try in order: antenna outside the metal box; clamp the unit's supply cable elsewhere in the room (changes 3.1.7); move the receiver (USB extension, about 5 m); raise transmit power; a relay board last.
- **Output:** the RSSI per position and the chosen channel, in a short summary in `calibration/espnow/results_20261216/`.

## T4. Different rates into one line of data

Purpose: show that nodes with different sampling rates can be collected together and lined up on one time base.

**Rates to test** (from the study design):

| Node | Rate | How it arrives |
|---|---|---|
| Vibration | 100 Hz | 4 packets per second of 25 samples |
| Current | 10 Hz | batches of 10 |
| Airflow | 10 Hz | batches of 10 |
| Ambient (BME280) | 10 Hz | batches of 10 |
| Probes A, B, C | about 1 Hz (rate **TBD**; 12-bit cannot do 10 Hz) | 1 value set per second, or sent with the ambient batch |

**The line.** Define a base time step of 100 ms (10 Hz). One line is one step with this proposed content (**TBD**, confirm with the researchers):

- `step`, `t_ms` since START
- ambient temperature, RH
- probe A, B, C (the latest value, and its age in ms because probes are slower)
- current RMS
- airflow
- vibration: the 10 samples in that step stay in their own raw 100 Hz file; the line carries only a per-step summary for display (for example the RMS of the 10 samples)
- a completeness flag per node (all expected samples present in this step)

Raw per-node files stay untouched, as in the 2026-12-07 plan; the line is built from them on the laptop. Offsets and calibration are not applied here.

**T4a, fake data (no sensors).** Every node sends a counter as its value, stamped with its own time since START. This tests the plumbing alone.
- Run ten 60-s trials with all four nodes started together by a START from the laptop.
- Check: each node's raw file has the right number of samples (vibration 6,000; the others 600; probes about 60); no gaps in sequence; the built file has 600 lines; each node's counter in line `k` equals the expected value for that step.
- Check duplicates (ESP-NOW's retries can deliver a packet twice) and out-of-order packets: the builder must drop duplicates by `(node_id, trial_id, seq)` and place late packets correctly.

**T4b, time alignment.**
- **START spread:** each node answers START immediately with an acknowledgement carrying its local time; the receiver prints the arrival time of each. The spread is the START skew. Target: under 50 ms (**proposed** from the earlier plan).
- **Clock drift:** run one 10-minute trial; compare each node's elapsed time with the receiver's arrival time. ESP32 crystals drift by tens of parts per million, about 2 ms over 60 s, so the check is that drift stays small enough not to matter inside one 60-s trial.
- **Physical event check (with real sensors):** one event that every node can see: a tap on the table (vibration spike), a heater or appliance switched on at the clamp (current step), a short puff on the anemometer (airflow). Mark the time of the event in each node's file; the differences are the real alignment error. Temperature and RH cannot be used for this (too slow).
- **Pass:** START spread and event lag both under the target, and the same on repeat.

**T4c, real sensors, all rates, at the field positions.**
- Ten 60-s trials with the real sensors on all four nodes. Check the same file counts, the built file, and the completeness flags.
- **Loss handling:** deliberately unplug or move one node for part of a trial; the line's completeness flag for that node must drop and the trial must be marked incomplete. Reconnect it and confirm the next trial is clean.
- **Pass:** ten complete trials with 600 lines each, no missing packets, completeness flags all true, and the loss rule decided from what happened (the earlier plan says repeat any trial with a missing packet; keep that if loss is zero here).

## T5. Endurance and failure behaviour

- **One-hour run:** all four nodes at the final positions and planned rates, one hour, counting missing packets (this is the roadmap's "hour-long test for lost packets"). Pass: 0 missing, or a loss rate low enough that the repeat-trial rule is acceptable (**TBD** from the result).
- **Node reboot mid-trial:** the receiver and logger must flag it, the node must not start recording until it gets a START, and a repeated START with the same `trial_id` must be ignored.
- **Receiver unplugged and replugged:** nodes keep sending; the logger reconnects and marks the gap.
- **Out of range and back:** the node recovers without a reset.
- **ABORT** during a trial stops all nodes and the logger marks the trial aborted.

## Order of work (suggested for 2026-12-16)

1. Common setup, board inventory, MAC list, channel scan.
2. T1 for all five boards.
3. T2 at 0.5 m.
4. T3 at the real positions, starting with P1 (the current node) since it is the main risk.
5. T4a with fake data if time allows (it needs the logger builder).
6. T4b, T4c and T5 once the sensors are on the nodes.

If time runs out, T1 to T3 are the minimum; they decide the channel, the receiver position and whether the current node needs a different mount. T4 and T5 can follow once the logger exists.

## What each test decides

| Test | Decides |
|---|---|
| T1 | Which board is the receiver, which is the ambient node (least critical); MAC table |
| T2 | Packet sizes, batch sizes, queue depth |
| T3 | Channel, receiver position, current node mounting, whether a relay or higher power is needed |
| T4 | The line format, the START method, the time alignment error, the loss rule |
| T5 | Whether the link is reliable enough for hour-long collection; restart behaviour |

## Open items

- Probe sampling rate and how probes ride in the packets.
- Exact content of the one-line row (especially the vibration summary), and the 100 ms step.
- The START method (unicast to each node vs. broadcast) and the skew target.
- The loss rule (repeat any trial with a missing packet, or allow a small loss) after T2 and T5.
- Where to store test results (proposed `calibration/espnow/results_20261216/`).
