# T1. Board check (every board, one at a time)

**Purpose:** find a dead board or a weak antenna before any placement test.
**Place:** one room, boards 0.5 m apart, line of sight, away from metal. **Needs:** boards R, 1 to 4, test sender and receiver sketches, capture script.

## Settings
Channel 1, payload 100 bytes, 10 packets per second, 120 s per run (1,200 packets). Command test: 100 commands per second is not used; 10 per second, 1,000 commands (100 s).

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
4. Run for 120 s, then stop the capture. Save as `T1a_board<N>_<hhmm>.csv`.
5. Write the counts and RSSI in the sheet.
6. Repeat for the next board in the same position.

### 2. T1b, commands from the receiver (repeat for boards 1 to 4)
1. Use the command-echo setting in the sketches: R sends numbered commands at 10 per second to the node, the node echoes the number.
2. Run for 100 s. Save as `T1b_board<N>_<hhmm>.csv`.
3. Record missing in each direction and the round-trip time (mean and max).

### 3. T1c, role swap (only if any board fails T1a or T1b, or to confirm R)
1. Flash the receiver sketch on a board that passed (for example board 1) and the sender sketch on R.
2. Repeat T1a for R as a sender.
3. If R passes as a sender but fails as a receiver, R is the problem. If a node fails with the good board as receiver, the node is the problem.

## Record sheet

| Board | MAC | T1a sent | T1a received | T1a missing | RSSI mean | RSSI min | T1b missing (to node) | T1b missing (echo) | Round trip mean (ms) | Round trip max (ms) | Pass? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R | | | | | | | | | | | |
| 1 | | | | | | | | | | | |
| 2 | | | | | | | | | | | |
| 3 | | | | | | | | | | | |
| 4 | | | | | | | | | | | |

## Pass / fail
- **Pass:** 0 missing in T1a and T1b; round trip well under 50 ms (proposed; measure first); each board's mean RSSI within about 6 dB of the others.
- **Fail:** any loss, or a board more than about 10 dB below the others.
- **If fail:** check the board, reseat the antenna area (no metal or battery over it), power from a different supply, retest. If still bad, give that board the ambient node role (the least critical) or replace it.

## Decides
Which board is the receiver, which is the ambient node, and the MAC table for the receiver sketch.
