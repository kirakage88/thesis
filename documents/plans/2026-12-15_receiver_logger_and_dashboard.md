# Plan: Receiver firmware, Python logger (Option A) and live dashboard (Option B) (2026-12-15, Option B revised 2026-12-16)

**Status:** design only; no code written. Written when the researchers ask for sketches. Items marked **TBD** need a decision or a bench test.

**Builds on** `documents/plans/2026-12-07_receiver_data_collection.md` (messages, packet header, DATA payloads, logger folder layout, build order). That plan stays the protocol reference; this plan adds the order of work, and the live dashboard. Where they differ, this plan wins:

- The vibration accelerometer filter is about 41 Hz (`ACCEL_CONFIG2` 0x1D = 0x03, MPU6500), not `MPU6050_BAND_44_HZ`.
- The TFT is removed (decided 2026-12-15). "Defense extras (live display)" are replaced by Option B below.
- "No Wi-Fi router" holds for both options. The receiver has no access point and no web code (revised 2026-12-16; replaces the soft-AP status page).

## Decisions (2026-12-15)

1. **Option A, the Python logger over USB, is built first** and is the data-collection path. Time is limited, and it is needed right after the ESP-NOW range check (Step 0).
2. **Option B, a live dashboard served by the Python logger on the laptop, is second** (revised 2026-12-16). Python alone reads the COM port and saves the data; the page only displays. It is never required for collection.
3. **TFT is removed.** `codes/prototyping/tft_complete/` stays as read-only reference. The roadmap step "Connect the touch screen" is deleted.
4. **Supabase is not used now.** After the thesis (decided 2026-12-17), the receiver uploads to Supabase itself; that is its purpose in the product. During the experiment/thesis the receiver does not upload: data goes over USB to the Python logger. See Supabase below.
5. The page is minimal HTML, CSS and JS in the style of the final dashboard design, which the researcher will supply.

## Step 0. ESP-NOW range and link check (2026-12-16, before any of the below)

The current node is the risk: it sits at the electrical panel, probably a metal box and possibly behind a wall.

- Use a throwaway test pair of sketches (not the final firmware): a sender with a sequence number and a receiver that prints sequence, node id and RSSI per packet. Channel fixed (proposed: 1), Wi-Fi power save off.
- Put the receiver where the laptop will be. Put the sender at: (a) the current node position at the panel, (b) the vibration node position on the indoor unit, (c) the airflow node position 3 m out.
- At each: run at least 5 minutes at about 10 packets per second, 100 Hz-equivalent batches if easy. Record RSSI (mean and worst) and missing sequence numbers.
- **Pass:** RSSI better than about −80 dBm and no missing packets. Otherwise try, in order: node antenna outside the metal box; clamp the unit's supply cable elsewhere in the room (changes 3.1.7); move the receiver (USB extension up to about 5 m); `WiFi.setTxPower()`; a relay (last resort).
- Output: a short note of the RSSI per position and the chosen channel. Put it in `experiment/` (not `documents/notes/`).

## Shared design (both options)

- **Receiver firmware:** `codes/experiment/receiver_node/receiver_node.ino`, own vendored `libraries/`, core 3.x. The same firmware serves both options. Option B must never be able to break Option A.
- **Receive callback:** copy the packet into a FreeRTOS queue and return. Never parse or print inside it. Queue depth sized for four nodes arriving together (**TBD**, about 32 to 64 packets).
- **Fixed channel:** the same value set explicitly on every node and the receiver (`esp_wifi_set_channel()`, and `peerInfo.channel` equal to it).
- **Serial output, one line per packet, text:** `D,<node_id>,<trial_id>,<seq>,<t_first_ms>,<n>,<payload fields>` plus the RSSI of the packet as a trailing field. STATUS lines `S,<node_id>,<flags>,<rssi>`. Exact fields **TBD** with the sketches; keep the line format in one place (the logger's parser and the receiver's printer must be changed together). No pressure, voltage or power fields anywhere.
- **USB bandwidth:** the ESP32-C3 uses native USB CDC, so the baud setting does not limit speed. Estimated load is a few KB/s of text for four nodes, well inside it. Check with the full set in the pilot.
- **Commands from the laptop:** `START <trial_id>` and `ABORT` over serial, forwarded to the nodes by ESP-NOW as in the 2026-12-07 plan. A repeated START with the same trial_id is ignored by the node.
- **Time alignment:** the receiver sends START to every node at (nearly) the same moment; each node timestamps samples in ms since its own START. The laptop checks the spread of START reception times (target under 50 ms, proposed).

## Option A. Python logger (first)

**Files:** `codes/experiment/receiver_node/receiver_node.ino`, `codes/experiment/logger/trial_logger.py`, output `experiment/data/` (proposed), one folder per trial.

### Receiver (A)
- Init Wi-Fi in station mode, set the channel, init ESP-NOW, register the callback, register each node's MAC as a peer (needed for START and ABORT).
- Loop: pop packets from the queue, print one text line each, read serial commands, forward START and ABORT. No filtering, features, or storage.
- Node MACs in one table at the top of the sketch (**TBD**: read from the boards).

### Logger (A)
- `pyserial` reader on the receiver's COM port; `COM` port as an argument.
- Before a start: wait until all expected nodes have sent a recent STATUS; allow starting with a subset only when told to (so it works while nodes are still being built).
- Ask for the trial details from the 2026-12-07 plan (`unit_id, unit_type, visit_id, phase, fault_type, pair_id, location, setpoint_meta, room_air_speed, room_air_speed_method`).
- Send START, collect lines for 60 s plus a short tail, remove duplicates by `(node_id, trial_id, seq)`.
- Write `vibration.csv, ambient.csv, probes.csv, current.csv, airflow.csv, metadata.json` into a new folder; never overwrite a folder. Raw only: offsets and calibration are applied later in the pipeline.
- Print expected vs. received packets per node and mark the trial complete or incomplete. Print RSSI and gap counts live.
- Keep the logger a single file with plain functions; no GUI (the Option B page is a separate, optional file). Run it with the `.venv` from `codes/python/`; add `pyserial` (already pinned).

### Phases (A)
1. **A1, vibration + receiver + logger.** Done: ten 60-s trials, each 6,000 samples, no missing packets, sample interval close to 10 ms.
2. **A2, add ambient, current, airflow** one at a time. Done: each passes ten trials with complete files.
3. **A3, all four together at field positions.** Done: ten complete trials with the timing spread recorded.

If Step 0 fails for the current node, A1 and A2 still proceed with the other nodes.

## Option B. Live dashboard served by the logger (second; revised 2026-12-16)

**Goal:** see node status and link quality in a browser on the laptop. Data path: nodes -> ESP-NOW -> receiver -> USB -> Python logger -> CSVs, and the logger also serves the page. The page never opens the COM port.

### Behaviour
- **Server:** Python's standard `http.server` in a background thread of the logger, bound to `127.0.0.1` only. No new dependencies. Turned on with a `--dashboard` option; off by default.
- **Endpoints:** `GET /` the page; `GET /status.json`, polled every 1 to 2 s.
- **Status shown:** receiver and node MACs; per node online/offline, last-packet age, RSSI, packets per second, missing sequence count, sensor error flags; current trial id and elapsed time; folder of the last trial and whether it was complete; "Supabase: disabled (saving locally)".
- **View only in v1.** Trials are started from the logger's terminal. Node names and the session label are logger settings, not page controls.

### Constraints
- The serial reader and CSV writing never wait on the web thread; the page reads a copy of the latest status. A browser closing or a server error must not stop a trial.
- No external resources: system font stack, inline SVG, no CDN. Plain HTML, CSS and JS, starting from the style of `codes/calibration/battery_check/battery_dashboard.html` until the researcher supplies the final design.

### Files
- `codes/experiment/logger/dashboard.html` (one file), served by `codes/experiment/logger/trial_logger.py`.

### Phases (B)
1. **B1:** `--dashboard` serves `/status.json` and a bare table. Done: the browser shows each node's state while ten trials complete as in Option A.
2. **B2:** apply the design. Done: the page shows all status items above.

## After the thesis: product architecture (decided 2026-12-17; not part of this plan's work)

After the thesis (decided 2026-12-17), the receiver uploads to Supabase itself; that is its purpose in the product. During the experiment/thesis the receiver does not upload: data goes over USB to the Python logger.

- **Final Dashboard:** commercial, real-time monitoring, reads Supabase. No serial connection.
- **Setup Dashboard:** admin only, separate; configures the receiver over the serial port, like a router's setup page.
- To design then: the receiver joins site Wi-Fi, so ESP-NOW must use the router's channel on every node; something must compute anomaly scores; keys are never committed or shared.

## Defense

Show: the dashboard on the laptop (receiver and node MACs, online/RSSI, Supabase "disabled"), the logger printing live counts, and one finished trial folder of CSVs.

## Roadmap mapping

| Roadmap step (Stage 3 Firmware / Stage 4) | Plan section |
|---|---|
| Check the ESP-NOW range and link | Step 0 |
| Write the receiver firmware (Option A) | A, Receiver |
| Write the Python logger (Option A) | A, Logger |
| Build the live dashboard (Option B) | B |
| Record raw data on the laptop (Stage 4, existing) | A phases |
| Connect the touch screen | **Removed** |
| Make the wireless link reliable (existing) | Shared design, Step 0, A3 |

## Open items

- Result of Step 0 (channel, current node placement).
- Final serial line format and queue depth.
- Node and receiver MAC addresses.
- The dashboard design from the researcher.
- Probe sampling rate (still undecided, from the 2026-12-07 plan).

## Done means

- Option A: A1 to A3 pass; the logger writes complete trial folders and reports gaps.
- Option B: the page works as in B1 and B2; Option A is unaffected with `--dashboard` off.
- The TFT is not referenced in any active plan, roadmap step, or AGENTS.md.
