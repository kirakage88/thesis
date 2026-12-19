# T5. Endurance and failure behaviour

**Purpose:** confirm the link is reliable over a long run and recovers from faults.
**Needs:** T1 to T4 passed, all nodes at the final positions with real sensors, logger running, charged batteries.

About 5 to 10 minutes: T5b to T5e, about 1 minute each. T5a (ten-minute run) was dropped on 2026-12-19.

**Node 2 (decided 2026-12-17):** it uploads over Wi-Fi, not ESP-NOW. For it, "out of range" and "reboot" mean losing Wi-Fi or power: out of range should recover all rows (use `--refetch`), a reboot should mark the trial incomplete. ABORT and START do not reach it.

## T5a. Ten-minute run (removed 2026-12-19)
The researchers dropped it: the data is checked trial by trial, so there is no need for a long unattended run. Nothing in T5b to T5e depends on it.

## T5b. Node reboot mid-trial
1. Start a 60-s trial.
2. At about 20 s press the reset button (or unplug and replug) on one node.
3. Expected: the logger flags the node as lost, the node does not record again until it receives a START, and the trial is marked incomplete.
4. Type `c` in the logger: the node should say it RESTARTED during the trial (its uptime is shorter than the trial's age). The node forgets the trial after a reset, so a repeated START with the same id is not tested here (it is ignored only while the node is still recording).
5. Wait for the node's `BOOT` line, then run a new trial: it must be COMPLETE.

**One node is enough (decided 2026-12-19):** run `python trial_logger.py --port COM11 --sensor <ambient, vibration or airflow>` with only that node and R powered. The reboot behaviour is per node. Use an ESP-NOW node, not the current node (it has no START).

## T5c. Receiver unplugged and replugged
1. Start a trial; at about 20 s unplug R's USB cable for 5 s, then plug it back in.
2. Expected: nodes keep sending; the logger reconnects and marks the gap.

## T5d. Out of range and back
1. With a node at its field position, carry it out of range (outside the room, 20 m or more away, as in T3) for 20 s, then bring it back.
2. Expected: it recovers without a reset and the logger marks the missing interval.

## T5e. ABORT
1. Start a trial; at about 20 s press **a** in the logger (or type `a` between trials to send ABORT to all nodes).
2. Expected: all nodes stop, the logger marks the trial aborted, and the next START works.

## Record sheet

| Test | Start time | Duration | Missing (node 1) | Missing (node 2) | Missing (node 3) | Missing (node 4) | Longest gap (s) | Behaved as expected? | Notes |
|---|---|---|---|---|---|---|---|---|---|
| T5b | 2026-12-19 03:29 | 60 s | | | 115 packets of 240 (vibration node alone) | | about 29 s | Yes | Node reset at about 31 s; trial INCOMPLETE 125/240; the next trial (03:31) COMPLETE. |
| T5c | 2026-12-19 09:19 | cut at about 22 s | | | 2250 of 6000 samples kept (vibration alone) | | n/a | Yes (new logger) | Receiver unplugged: logger saved the data, moved the trial to INVALID (`receiver connection lost`), reopened the port itself. The old logger lost the trial (empty folder, 03:36). |
| T5d | 2026-12-19 03:37 | 60 s | 0 | | 0 | 0 | none | Link held; loss and recovery not exercised | About 4 walls between node and receiver, RSSI down to -98 dBm, 240/240 packets, 0 duplicates. |
| T5e | 2026-12-19 09:09 | aborted at about 40 s | 14 of 60 packets not made | stopped by nothing (Wi-Fi) | 56 of 240 not made | 14 of 60 not made | n/a | Yes | All three ESP-NOW nodes stopped at about 46 s of data; trial moved to INVALID; `c` showed all nodes OK afterwards. Current node cannot hear ABORT. |

## Outcome (closed 2026-12-19)
T5b, T5c and T5e behave as expected; T5d held at -98 dBm through about 4 walls with nothing lost, so recovery after a real link loss was not exercised (limitation; T4c's dropout trial gave INCOMPLETE `missing [4]` as intended). T5c needed the logger fix (save what was collected, reopen the port); the confirm trial after the reconnect was not recorded here. The T5e check exposed two misleading messages for aborted trials, fixed the same day. T5a was dropped. Decision: the link is good enough to start the pilot.

## Pass / fail
- **Pass:** T5a 0 missing, or a loss rate low enough that the repeat-trial rule is acceptable (decide from the result); T5b to T5e behave as expected.
- **Fail:** note exactly what happened and when; fix in firmware and repeat.

## Decides
Whether the link is reliable enough for a full visit of back-to-back trials, and the restart behaviour the logger must handle.
