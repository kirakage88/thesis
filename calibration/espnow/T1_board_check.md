# T1. Board check (every board, one at a time)

**Purpose:** find a dead board or a weak antenna before any placement test.
**Place:** one room, boards 0.5 m apart, line of sight, away from metal. **Needs:** boards R, 1 to 4, test sender and receiver sketches, capture script.

## Settings
Channel 1, payload 100 bytes, 10 packets per second, 60 s per run (600 packets). Command test: 10 commands per second, 300 commands (30 s). About 15 minutes for four boards, after flashing.

## Procedure

### 0. Inventory (once)
1. Label each board R, 1, 2, 3, 4 with tape.
2. Flash the receiver sketch on R. Open Serial; write down R's MAC. Disconnect R.
3. For each of boards 1 to 4: flash the sender sketch with that board's node id, read its MAC from Serial, write it down.
4. Fill the MAC table below. Put the MACs in the receiver's node table later.

### 1. T1a, each board as a sender (repeat for boards 1, 2, 3, 4)
1. R on the laptop with the receiver sketch, USB connected. Start the capture script.
2. Place the sender board 0.5 m from R, antenna end pointing the same way each time.
3. Power the sender (USB power bank or laptop). Start timing.
4. Run for 60 s, then stop the capture. Save as `T1a_board<N>_<hhmm>.csv`.
5. Write the counts and RSSI in the sheet.
6. Repeat for the next board in the same position.

### 2. T1b, commands from the receiver (repeat for boards 1 to 4)
1. Use the command-echo setting in the sketches: R sends numbered commands at 10 per second to the node, the node echoes the number.
2. No reflash needed: the T1a sketch also echoes (`SEND_DATA 1`). Keep the board where it is and send `c <N> 300`, capturing for 40 s. Save as `T1b_board<N>_<hhmm>.csv`.
3. Record missing in each direction and the round-trip time (mean and max).

### 2b. T1d, sender nodes on battery (added 2026-12-16)
The sender nodes run from an 18650 through a TP4056 and a switch, not from USB. Steps 1 and 2 above (USB, bare board) compare the boards; this step checks the real power setup.
1. Use the node in its final enclosure with a fully charged cell. Read the cell voltage first (`codes/calibration/battery_check/`) and write it down.
2. Read the voltage with a meter if the node already has the sender sketch. Start the capture on R (receiver on the laptop USB), then switch the node on with its own switch. Keep the other nodes switched off. The node prints nothing on battery; judge from R's `N,` lines.
3. Same position, same antenna direction, 60 s as in T1a. Save as `T1d_board<N>_bat_<hhmm>.csv`.
4. Compare RSSI with the same board's T1a result. A drop of more than about 5 dB means the cell, TP4056 or wiring is blocking the antenna: move the antenna end away and retest.
5. If packets are lost only on battery, suspect voltage sag on radio bursts: retest with a freshly charged cell, then with a cell near 3.4 V, and note both voltages.

### 3. T1c, role swap (only if any board fails T1a or T1b, or to confirm R)
1. Flash the receiver sketch on a board that passed (for example board 1) and the sender sketch on R.
2. Repeat T1a for R as a sender.
3. If R passes as a sender but fails as a receiver, R is the problem. If a node fails with the good board as receiver, the node is the problem.

## Record sheet

| Board | MAC | T1a sent | T1a received | T1a missing | RSSI mean | RSSI min | T1b missing (to node) | T1b missing (echo) | Round trip mean (ms) | Round trip max (ms) | T1d cell V | T1d missing | T1d RSSI mean | Pass? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R | | | | | | | | | | | n/a | n/a | n/a | |
| 1 | | | | | | | | | | | | | | |
| 2 | | | | | | | | | | | | | | |
| 3 | | | | | | | | | | | | | | |
| 4 | | | | | | | | | | | | | | |

## Pass / fail
- **Pass:** 0 missing in T1a and T1b; round trip well under 50 ms (proposed; measure first); each board's mean RSSI within about 6 dB of the others.
- **T1d (battery):** 0 missing, and mean RSSI within about 5 dB of the same board's T1a.
- **Fail:** any loss, or a board more than about 10 dB below the others.
- **If fail:** check the board, reseat the antenna area (no metal or battery over it), power from a different supply, retest. If still bad, give that board the ambient node role (the least critical) or replace it.

## Decides
Which board is the receiver, which is the ambient node, and the MAC table for the receiver sketch.
