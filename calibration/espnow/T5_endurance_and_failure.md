# T5. Endurance and failure behaviour

**Purpose:** confirm the link is reliable over a long run and recovers from faults.
**Needs:** T1 to T4 passed, all nodes at the final positions with real sensors, logger running, charged batteries.

About 15 minutes: T5a 10 minutes, T5b to T5e about 1 minute each.

## T5a. Ten-minute run
1. All four nodes at the field positions, receiver at the laptop spot, channel as chosen in T3.
2. Start the logger and START a long run (or repeated 60-s trials back to back). Note the start time.
3. Run 10 minutes. Do not touch anything. Note any person or equipment moving near the nodes.
4. Stop. Count missing packets per node and the longest gap. Record battery voltage at the start and end if the node reports it.
5. The sender nodes run on their 18650 cells (no USB), so measure each cell with a meter or `battery_check` before the start and after the end, and write both voltages in the notes. Start with fully charged cells.
6. Optional, outside the 15 minutes: repeat once with the cells near 3.4 V (or the lowest level the node will be used at) to see whether loss rises as voltage falls. Note the voltage at which any loss or reboot appears.

## T5b. Node reboot mid-trial
1. Start a 60-s trial.
2. At about 20 s press the reset button (or unplug and replug) on one node.
3. Expected: the logger flags the node as lost, the node does not record again until it receives a START, and the trial is marked incomplete.
4. Send START again with the same trial id: the node must ignore it (repeated START with the same trial id is ignored). Run a new trial id: it must be clean.

## T5c. Receiver unplugged and replugged
1. Start a trial; at about 20 s unplug R's USB cable for 5 s, then plug it back in.
2. Expected: nodes keep sending; the logger reconnects and marks the gap.

## T5d. Out of range and back
1. With a node at its field position, carry it out of range (outside the room, 20 m or more away, as in T3) for 20 s, then bring it back.
2. Expected: it recovers without a reset and the logger marks the missing interval.

## T5e. ABORT
1. Start a trial; at about 20 s send ABORT from the logger.
2. Expected: all nodes stop, the logger marks the trial aborted, and the next START works.

## Record sheet

| Test | Start time | Duration | Missing (node 1) | Missing (node 2) | Missing (node 3) | Missing (node 4) | Longest gap (s) | Behaved as expected? | Notes |
|---|---|---|---|---|---|---|---|---|---|
| T5a | | | | | | | | | |
| T5b | | | | | | | | | |
| T5c | | | | | | | | | |
| T5d | | | | | | | | | |
| T5e | | | | | | | | | |

## Pass / fail
- **Pass:** T5a 0 missing, or a loss rate low enough that the repeat-trial rule is acceptable (decide from the result); T5b to T5e behave as expected.
- **Fail:** note exactly what happened and when; fix in firmware and repeat.

## Decides
Whether the link is reliable enough for a full visit of back-to-back trials, and the restart behaviour the logger must handle.
