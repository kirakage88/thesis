# T3. Range and placement

**Purpose:** find the margin at each real position, and the effect of obstacles. The current node at the electrical panel is the main risk.
**Needs:** T1 and T2 passed, sender sketch (planned traffic), receiver at the laptop spot, tape measure, phone Wi-Fi scan.

**Safety:** do not open the live electrical panel. Mount the node outside the box on the wall or a bracket. For the "inside a metal box" case, use a spare closed metal box or cabinet, not the panel.

## Fixed setup
Receiver R stays at the spot where the laptop will be during collection, in the same position for every test below. Channel 1 first. Flash the nodes with `TEST_T1A` (10 packets per second, so one minute gives 600 packets). One node at a time, 1 minute per run, then all four together for 2 minutes. About 15 minutes including moving the boards. Parts C and D are done only if something fails and are not in the 15 minutes. Record the RSSI mean, min, max, missing, and send failures.

## Procedure

### A. Real positions (1 min each)

1. **P1 current node, outside the box.** Fix board 2 on the wall or bracket beside the panel, the antenna end away from the metal. Save `T3_P1_outside_<hhmm>.csv`.
2. **P1 in a closed metal box (stand-in for the panel).** Put board 2 inside a spare closed metal box or cabinet, door closed. Save `T3_P1_box_closed_<hhmm>.csv`.
3. **P1 rotated.** Back outside, turn the node 90° so the antenna points another way. Save `T3_P1_rot90_<hhmm>.csv`.
4. **P2 vibration node.** Fix board 3 on the right side of the indoor unit as in the mounting protocol, in its enclosure with the battery. Save `T3_P2_<hhmm>.csv`.
5. **All together (2 min).** All four at their positions at once: P1, P2, P3 (board 4 at 3 m straight out from the louver, measured) and P4 (board 1 at its field position). This run also gives the P3 and P4 results. Save `T3_all_<hhmm>.csv`.

Only if a run above fails or is weak: repeat it with the box door open, the node rotated 90°, or a person standing between the node and R.

### B. Outside the room (1 min)
1. Use board 2 outside the room, at least 20 m from R (measure it or count paces), with walls and a closed door between them. Save `T3_room_outside_<hhmm>.csv`.
2. Note the distance in metres and the number of walls.
3. An inside-the-room run (farthest point, line of sight) is needed only if the outside run fails.

### C. Channel check (only if a position has loss or weak RSSI)
1. At the position with the weakest RSSI or any loss, run 1 minute on channel 1, then 6, then 11. Change the channel constant in both sketches and reflash both boards each time. Use the least busy channel from the scan as a fourth if different.
2. Save `T3_channel_<ch>_<hhmm>.csv`. Record missing and RSSI for each.
3. Do this during the busiest time of day at the site.

### D. Transmit power (only if any position fails)
1. At the failing position, raise TX power with `WiFi.setTxPower()` (note the value, for example `WIFI_POWER_19_5dBm`). Run 1 minute.
2. Save `T3_txpower_<value>_<hhmm>.csv` and compare.

## Record sheet

| Run | Position | Obstacle / change | RSSI mean | RSSI min | Sent | Received | Missing | Send failures | Pass? |
|---|---|---|---|---|---|---|---|---|---|
| P1 outside | panel | none | | | | | | | |
| P1 box closed | stand-in box | door closed | | | | | | | |
| P1 box open (if needed) | stand-in box | door open | | | | | | | |
| P1 rot90 | panel | rotated 90° | | | | | | | |
| P1 person (if needed) | panel | person in line | | | | | | | |
| P2 | indoor unit | enclosure + battery | | | | | | | |
| P2 rot90 (if needed) | indoor unit | rotated 90° | | | | | | | |
| P3 | 3 m from louver | line of sight | | | | | | | |
| P4 | ambient position | | | | | | | | |
| All | all four | together | | | | | | | |

Long-range runs (2026-12-17, board 2, TX 8.5 dBm):

| Run | Wall in between | Distance (m) | RSSI mean | RSSI min | Sent | Received | Missing | File |
|---|---|---|---|---|---|---|---|---|
| LR 1 | inner wall only | | -91.1 | -96 | 605 | 604 | 1 | `T3_P1_LR_1636.csv` |
| LR 2 | NOT the outer thick wall (file name is wrong; exact spot to be noted) | | -94.1 | -100 | 609 | 595 | 14 | `T3_P1_LR_outer_wall_1650.csv` |
| LR 3 | outer thick wall (compressor side), to be done at a different location | | | | | | | |

All four together, long range, `TEST_T1A` (10 packets/s each), `T3_all_LR_1715.csv`: **fail**.

| Board | RSSI mean | RSSI min | Sent | Received | Missing | Duplicates |
|---|---|---|---|---|---|---|
| 1 | -88.9 | -94 | 1203 | 1102 | 101 (8.4 %) | 37 |
| 2 | -94.7 | -100 | 1164 | 431 | 733 (63 %) | 13 |
| 3 | -92.9 | -99 | 1203 | 1150 | 53 (4.4 %) | 20 |
| 4 | -92.0 | -98 | 1202 | 1145 | 57 (4.7 %) | 55 |

All four together, long range, planned traffic (`TEST_PLANNED`), 120 s, `T3_all_LR_planned_1733.csv`: **0 missing** (R moved to a more central spot; signal still weak).

| Board | RSSI mean | RSSI min | Sent | Received | Missing |
|---|---|---|---|---|---|
| 1 | -85.6 | -89 | 121 | 121 | 0 |
| 2 | -93.0 | -97 | 121 | 121 | 0 |
| 3 | -90.5 | -99 | 482 | 482 | 0 |
| 4 | -83.3 | -87 | 120 | 120 | 0 |

Same setup, 600 s, `T3_all_LR_planned_10min_1736.csv`: **board 2 fails**.

| Board | RSSI mean | RSSI min | Sent | Received | Missing |
|---|---|---|---|---|---|
| 1 | -86.2 | -95 | 600 | 600 | 0 |
| 2 | -94.2 | -100 | 601 | 551 | 50 (8.3 %) |
| 3 | -89.6 | -96 | 2401 | 2400 | 1 |
| 4 | -88.4 | -99 | 601 | 601 | 0 |

Same setup with resending on board 2, 300 s, `T3_all_LR_resend_5min_1755.csv`: **0 missing on all boards**.

| Board | RSSI mean | RSSI min | Sent | Received | Missing | Duplicates |
|---|---|---|---|---|---|---|
| 1 | -89.3 | -94 | 301 | 301 | 0 | 0 |
| 2 | -95.3 | -99 | 301 | 301 | 0 | 9 |
| 3 | -88.5 | -98 | 1202 | 1202 | 0 | 4 |
| 4 | -89.6 | -95 | 300 | 300 | 0 | 0 |

Same setup with resending, 600 s, `T3_all_LR_resend_10min_1803.csv`: **board 2 fails**. Boards 1, 3, 4: 0, 1 and 0 missing. Board 2: only 199 of about 600 messages arrived, nothing in the first 179 s, with further gaps of about 110 s and 175 s (RSSI mean -95.4).

Inside and outside the room:

| Condition | Distance (m) | Walls | RSSI mean | RSSI min | Missing | Pass? |
|---|---|---|---|---|---|---|
| Inside the room (if needed) | | 0 | | | | |
| Outside the room (at least 20 m) | | | | | | |

Channel check:

| Channel | RSSI mean | Missing | Notes |
|---|---|---|---|
| 1 | | | |
| 6 | | | |
| 11 | | | |

## Pass / fail
- **Pass (per real position):** RSSI better than about −80 dBm and 0 missing over the 1-minute run (600 packets); the outside-the-room run (at least 20 m, with walls) also has RSSI better than about −80 dBm and 0 missing, which shows spare margin beyond the real positions (proposed).
- **If P1 fails, in order:** (1) antenna outside the metal box; (2) clamp the unit's supply cable elsewhere in the room (changes 3.1.7); (3) move R (USB extension, about 5 m); (4) raise TX power; (5) a relay board; (6) special case for the current node only: connect it to Wi-Fi and upload to Supabase (`documents/plans/2026-12-17_current_node_wifi_supabase_fallback.md`). Record which fix worked.

## Decides
The channel, the receiver's position, the current node's mount, and whether a relay or higher power is needed. Write a one-page summary with RSSI per position and the chosen channel in `results_20261216/summary.md`.
