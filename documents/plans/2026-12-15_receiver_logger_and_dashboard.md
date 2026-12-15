# Plan: Receiver firmware, Python logger (Option A) and status page (Option B) (2026-12-15)

**Status:** design only; no code written. Written when the researchers ask for sketches. Items marked **TBD** need a decision or a bench test.

**Builds on** `documents/plans/2026-12-07_receiver_data_collection.md` (messages, packet header, DATA payloads, logger folder layout, build order). That plan stays the protocol reference; this plan adds the order of work, the receiver's two modes, and the status page. Where they differ, this plan wins:

- The vibration accelerometer filter is about 41 Hz (`ACCEL_CONFIG2` 0x1D = 0x03, MPU6500), not `MPU6050_BAND_44_HZ`.
- The TFT is removed (decided 2026-12-15). "Defense extras (live display)" are replaced by Option B below.
- "No Wi-Fi router" still holds for Option A. Option B makes the receiver a soft access point, but nothing else depends on it.

## Decisions (2026-12-15)

1. **Option A, the Python logger over USB, is built first** and is the data-collection path. Time is limited, and it is needed right after the ESP-NOW range check (Step 0).
2. **Option B, a status and config page served by the receiver, is second.** It holds no data and is never required for collection.
3. **TFT is removed.** `codes/prototyping/tft_complete/` stays as read-only reference. The roadmap step "Connect the touch screen" is deleted.
4. **Supabase is not used now.** When it comes back, the laptop logger uploads, not the receiver (see Supabase below).
5. The page is minimal HTML, CSS and JS in the style of the final dashboard design, which the researcher will supply.

## Step 0. ESP-NOW range and link check (2026-12-16, before any of the below)

The current node is the risk: it sits at the electrical panel, probably a metal box and possibly behind a wall.

- Use a throwaway test pair of sketches (not the final firmware): a sender with a sequence number and a receiver that prints sequence, node id and RSSI per packet. Channel fixed (proposed: 1), Wi-Fi power save off.
- Put the receiver where the laptop will be. Put the sender at: (a) the current node position at the panel, (b) the vibration node position on the indoor unit, (c) the airflow node position 3 m out.
- At each: run at least 5 minutes at about 10 packets per second, 100 Hz-equivalent batches if easy. Record RSSI (mean and worst) and missing sequence numbers.
- **Pass:** RSSI better than about −80 dBm and no missing packets. Otherwise try, in order: node antenna outside the metal box; clamp the unit's supply cable elsewhere in the room (changes 3.1.7); move the receiver (USB extension up to about 5 m); `WiFi.setTxPower()`; a relay (last resort).
- Output: a short note of the RSSI per position and the chosen channel. Put it in `experiment/` (not `documents/notes/`).

## Shared design (both options)

- **Receiver firmware:** `codes/experiment/receiver_node/receiver_node.ino`, own vendored `libraries/`, core 3.x. One compile flag, `ENABLE_DASHBOARD`, off for Option A. Option B must never be able to break Option A.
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
- Keep the logger a single file with plain functions; no GUI. Run it with the `.venv` from `codes/python/`; add `pyserial` (already pinned).

### Phases (A)
1. **A1, vibration + receiver + logger.** Done: ten 60-s trials, each 6,000 samples, no missing packets, sample interval close to 10 ms.
2. **A2, add ambient, current, airflow** one at a time. Done: each passes ten trials with complete files.
3. **A3, all four together at field positions.** Done: ten complete trials with the timing spread recorded.

If Step 0 fails for the current node, A1 and A2 still proceed with the other nodes.

## Option B. Status and config page on the receiver (second)

**Goal:** a minimal, modern-looking page to check the system without a laptop screen: MACs, node status, link quality, logger status. It holds no data and is not needed to collect data.

### Behaviour
- **Soft AP** with a fixed SSID and password (**TBD**, for example `EVAP-RX`; keep the password out of any file that is shared), on the same channel as ESP-NOW. Receiver runs `WIFI_AP` (or `AP_STA` only if needed); it never joins another network.
- **Server:** the ESP32 core's built-in `WebServer`, or `esp_http_server`, unless the design needs more (vendor `ESPAsyncWebServer` into the sketch's `libraries/` only then). At most two clients.
- **Endpoints:** `GET /` page; `GET /status.json` (polled every 1 to 2 s); `POST /config` (small JSON). Static files served gzipped with a cache header.
- **Status shown:** receiver MAC and each node's MAC; per node online/offline, last-packet age, RSSI, packets per second, missing sequence count, sensor error flags; logger connected (the logger sends a heartbeat line over serial, e.g. `H` every 2 s); Supabase status field, fixed to "disabled (saving locally)" for now; current trial id and elapsed time (read-only, started by the logger).
- **Config in v1 (kept short):** node enabled/disabled, node display name, session label. Stored in NVS (Preferences); survives reboot. Not on the page: calibration constants (corrections live in one file, applied in firmware or the pipeline, never both) and the ESP-NOW channel.
- **Sending config to nodes** uses the same ESP-NOW peers as START. Only when a setting truly has to reach a node; v1 settings can live on the receiver alone.

### Constraints
- Callback and serial printing are unchanged from Option A; the web work happens in `loop()`/its own task at lower priority and never blocks the queue.
- **Shared radio risk, tested in the pilot:** run the same trials with the page open (one phone polling) and closed. Accept only if missing packets do not increase. If they do, make the page setup-only (a button or a boot flag turns the access point off during collection).
- No external resources: system font stack, inline SVG icons, no CDN, no web fonts, no images. Target about 30 KB or less for all static files gzipped.
- Storage: firmware and page in program flash (about 4 MB on the Super Mini), settings in NVS. No sensor data is ever stored on the receiver.

### Files and build (B)
- `codes/experiment/receiver_node/dashboard/index.html`, `style.css`, `app.js` (source), plus a small script that gzips them into a header the sketch includes (`dashboard_assets.h`), so the `.ino` has no HTML in it.
- `style.css` starts with CSS variables (colour, spacing, radius, type scale) matching the final dashboard, so the two share tokens and component class names (card, badge, status dot, table row).
- **Needs from the researcher:** the design (Figma link or screenshots, HTML/CSS mock, palette, font names). Until then, build with a plain neutral style and the variables ready to swap.

### Phases (B)
1. **B1:** access point plus `/status.json` and a bare page showing the table. Done: a phone sees each node's MAC, RSSI and online state; Option A trials unchanged.
2. **B2:** apply the design; add the config form and NVS storage. Done: settings survive a reboot.
3. **B3:** shared-radio test (page open vs. closed). Done: the comparison is recorded and the keep-on or setup-only decision is made.

## Supabase (later, not now)

The receiver must not upload. To reach Supabase it would have to join a router with internet, forcing the access point and ESP-NOW channel to the router's channel and breaking the fixed channel on every node. Instead add an `--upload` option to the logger so the laptop sends the same lines. The page's Supabase status then reads the logger's heartbeat. Supabase credentials never go in the receiver firmware or in any file that is shared or logged.

## Defense

Show: the page on a phone (receiver and node MACs, online/RSSI, logger connected, Supabase "disabled"), the logger printing live counts, and one finished trial folder of CSVs. The laptop stays on USB; a phone views the page, so the laptop keeps its internet.

## Roadmap mapping

| Roadmap step (Stage 3 Firmware / Stage 4) | Plan section |
|---|---|
| Check the ESP-NOW range and link | Step 0 |
| Write the receiver firmware (Option A) | A, Receiver |
| Write the Python logger (Option A) | A, Logger |
| Build the receiver status page (Option B) | B |
| Record raw data on the laptop (Stage 4, existing) | A phases |
| Connect the touch screen | **Removed** |
| Make the wireless link reliable (existing) | Shared design, Step 0, A3 |

## Open items

- Result of Step 0 (channel, current node placement).
- Final serial line format and queue depth.
- Node and receiver MAC addresses.
- Soft AP SSID and password.
- The dashboard design from the researcher.
- Probe sampling rate (still undecided, from the 2026-12-07 plan).
- Whether v1 config needs anything beyond enabled/name/session label.

## Done means

- Option A: A1 to A3 pass; the logger writes complete trial folders and reports gaps.
- Option B: the page works as in B1 to B3 and the shared-radio test is recorded; Option A is unaffected with the flag off.
- The TFT is not referenced in any active plan, roadmap step, or AGENTS.md.
