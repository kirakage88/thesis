# T2. Load and packet size (at 0.5 m)

**Purpose:** confirm the planned traffic fits before range matters.
**Place:** same room as T1, all five boards close together (0.5 to 1 m). **Needs:** T1 passed, all four node boards, sender sketch with fake payloads, capture script.

## Settings (fake payloads, no sensors)

| Node | Packet | Rate |
|---|---|---|
| 3 vibration | 163 bytes (header + 25 samples × 3 axes × 2 bytes) | 4 per second |
| 1 ambient, 2 current, 4 airflow | about 60 bytes | 1 per second each |
| probes (if sent separately) | about 20 bytes | 1 per second |

Channel 1, TX power default.

## Procedure

About 15 minutes in total, including reflashing between runs.

### T2a, planned traffic (5 min)
1. R on the laptop, capture running.
2. Power all four nodes at the same moment (or send START from the laptop if the sketch has it). Note the start time.
3. Run 5 minutes. Stop. Save as `T2a_<hhmm>.csv`.
4. Count missing, duplicates, out of order per node. Also read the receiver's queue high-water mark from Serial.

### T2b, double load (2 min)
1. Same, with every rate doubled (vibration 8 per second, others 2 per second).
2. Run 2 minutes. Save as `T2b_<hhmm>.csv`.

### T2c, maximum size (1 min)
1. One node only (use board 3) sends 250-byte packets at 20 per second.
2. Run 1 minute. Save as `T2c_<hhmm>.csv`.
3. Confirm no packets are rejected (the sender's send status stays OK).

## Record sheet

| Run | Node | Sent | Received | Missing | Duplicates | Out of order | RSSI mean | Send failures | Queue high-water | Pass? |
|---|---|---|---|---|---|---|---|---|---|---|
| T2a | 1 | | | | | | | | | |
| T2a | 2 | | | | | | | | | |
| T2a | 3 | | | | | | | | | |
| T2a | 4 | | | | | | | | | |
| T2b | 1 | | | | | | | | | |
| T2b | 2 | | | | | | | | | |
| T2b | 3 | | | | | | | | | |
| T2b | 4 | | | | | | | | | |
| T2c | 3 | | | | | | | | | |

## Pass / fail
- **Pass:** 0 missing at the planned rate (T2a); under 0.1 % missing at double rate (T2b, proposed); T2c packets all arrive; the laptop shows no lost serial lines; the queue never fills.
- **If the queue fills:** enlarge it or print fewer characters per line, then repeat T2a.
- **If loss appears at the planned rate:** reduce batch size (fewer, bigger packets) or stagger node send times, then repeat.

## Decides
Packet sizes, batch sizes, queue depth, whether sends need staggering.
