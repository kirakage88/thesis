# T3. Range and placement

**Purpose:** find the margin at each real position, and the effect of obstacles. The current node at the electrical panel is the main risk.
**Needs:** T1 and T2 passed, sender sketch (planned traffic), receiver at the laptop spot, tape measure, phone Wi-Fi scan.

**Safety:** do not open the live electrical panel. Mount the node outside the box on the wall or a bracket. For the "inside a metal box" case, use a spare closed metal box or cabinet, not the panel.

## Fixed setup
Receiver R stays at the spot where the laptop will be during collection, in the same position for every test below. Channel 1 first. Planned traffic from one node at a time (the sender sketch for that node), 5 minutes per run, then all four together at the end. Record the RSSI mean, min, max, missing, and send failures.

## Procedure

### A. Real positions (5 min each)

1. **P1 current node, outside the box.** Fix board 2 on the wall or bracket beside the panel, the antenna end away from the metal. Run 5 minutes. Save `T3_P1_outside_<hhmm>.csv`.
2. **P1 in a closed metal box (stand-in for the panel).** Put board 2 inside a spare closed metal box or cabinet, door closed. Run 5 minutes. Save `T3_P1_box_closed_<hhmm>.csv`. Repeat with the door open. Save `T3_P1_box_open_<hhmm>.csv`.
3. **P1 rotated.** Back outside, turn the node 90° so the antenna points another way. Run 5 minutes. Save `T3_P1_rot90_<hhmm>.csv`.
4. **P1 with a person.** Same as step 1, with a person standing between the node and R. Run 5 minutes. Save `T3_P1_person_<hhmm>.csv`.
5. **P2 vibration node.** Fix board 3 on the right side of the indoor unit as in the mounting protocol, in its enclosure with the battery. Run 5 minutes. Save `T3_P2_<hhmm>.csv`. Repeat with the node rotated 90°.
6. **P3 airflow node.** Board 4 at 3 m straight out from the louver (measure it), line of sight. Run 5 minutes. Save `T3_P3_<hhmm>.csv`.
7. **P4 ambient node.** Board 1 at its field position. Run 5 minutes. Save `T3_P4_<hhmm>.csv`.
8. **All together.** All four at their positions at once. Run 10 minutes. Save `T3_all_<hhmm>.csv`.

### B. Inside the room and outside the room (5 min each)
1. Use one node (board 2) with the planned traffic.
2. **Inside the room:** receiver R and the node in the same room, the node at the farthest point from R that is still inside the room, line of sight. Run 5 minutes. Save `T3_room_inside_<hhmm>.csv`.
3. **Outside the room:** the node outside the room, at least 20 m from R (measure it or count paces), with walls and a closed door between them. Run 5 minutes. Save `T3_room_outside_<hhmm>.csv`.
4. Note the distance in metres and the number of walls for each.

### C. Channel check (at the worst position from A)
1. At the position with the weakest RSSI or any loss, run 5 minutes on channel 1, then 6, then 11. Change the channel constant in both sketches and reflash both boards each time. Use the least busy channel from the scan as a fourth if different.
2. Save `T3_channel_<ch>_<hhmm>.csv`. Record missing and RSSI for each.
3. Do this during the busiest time of day at the site.

### D. Transmit power (only if any position fails)
1. At the failing position, raise TX power with `WiFi.setTxPower()` (note the value, for example `WIFI_POWER_19_5dBm`). Run 5 minutes.
2. Save `T3_txpower_<value>_<hhmm>.csv` and compare.

## Record sheet

| Run | Position | Obstacle / change | RSSI mean | RSSI min | Sent | Received | Missing | Send failures | Pass? |
|---|---|---|---|---|---|---|---|---|---|
| P1 outside | panel | none | | | | | | | |
| P1 box closed | stand-in box | door closed | | | | | | | |
| P1 box open | stand-in box | door open | | | | | | | |
| P1 rot90 | panel | rotated 90° | | | | | | | |
| P1 person | panel | person in line | | | | | | | |
| P2 | indoor unit | enclosure + battery | | | | | | | |
| P2 rot90 | indoor unit | rotated 90° | | | | | | | |
| P3 | 3 m from louver | line of sight | | | | | | | |
| P4 | ambient position | | | | | | | | |
| All | all four | together | | | | | | | |

Inside and outside the room:

| Condition | Distance (m) | Walls | RSSI mean | RSSI min | Missing | Pass? |
|---|---|---|---|---|---|---|
| Inside the room | | 0 | | | | |
| Outside the room (at least 20 m) | | | | | | |

Channel check:

| Channel | RSSI mean | Missing | Notes |
|---|---|---|---|
| 1 | | | |
| 6 | | | |
| 11 | | | |

## Pass / fail
- **Pass (per real position):** RSSI better than about −80 dBm and 0 missing over 5 minutes; the outside-the-room run (at least 20 m, with walls) also has RSSI better than about −80 dBm and 0 missing, which shows spare margin beyond the real positions (proposed).
- **If P1 fails, in order:** (1) antenna outside the metal box; (2) clamp the unit's supply cable elsewhere in the room (changes 3.1.7); (3) move R (USB extension, about 5 m); (4) raise TX power; (5) a relay board last. Record which fix worked.

## Decides
The channel, the receiver's position, the current node's mount, and whether a relay or higher power is needed. Write a one-page summary with RSSI per position and the chosen channel in `results_20261216/summary.md`.
