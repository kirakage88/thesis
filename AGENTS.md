# AGENTS.md

Bachelor's thesis — Predictive Maintenance for Coiled Evaporators: ESP32-C3 + BME280/DS18B20/SCT-013/MPU6050/airflow sensors, ESP-NOW, Supabase, and ML.

**Architecture:** unsupervised anomaly detection only (Autoencoder, Isolation Forest, One-Class SVM, GMM); no supervised experiment is planned. The vibration spectrogram CNN is omitted (decided 2026-12-17); vibration is still sent as raw 100 Hz samples (other channels 10 Hz), and window features are computed on the laptop, not on the node. PMV (H3) uses a separately measured room air speed and does not depend on the airflow sensor.

**Sources of truth** (updated 2026-12-07):

1. `Thesis II Proposal Draft.docx` (repo root) — local copy of the SharePoint proposal, replaced from time to time, so re-read it before relying on details. It wins over everything else here.
2. The Google Doc [THESIS ROADMAP](https://docs.google.com/document/d/1H-MVjj99Le9qZt49boVRJQHz27qde1EQ16uz9E26pyY/edit) — current plan is the "Clean Roadmap" tab (6 stages, 64 checkbox steps since 2026-12-19 (two ESP-NOW paper steps added; plan `documents/plans/2026-12-19_espnow_validation_section.md`); synced to the 2026-12-07 plans, plus the airflow spec correction added 2026-12-09 and the DS18B20/BME280 draft sync added 2026-12-14). The first tab is the older roadmap. The Docs API can't read or set checkbox ticks: view them in the document preview, and the researchers tick boxes themselves.

`THESIS ROADMAP.md`, `thesis_proposal.md`, and `Thesis Proposal.pdf` in the repo are old versions. Parts of the draft itself are still old (3.2–3.6 and parts of Chapter 1 describe the earlier supervised, voltage-based design); follow 3.1 where they conflict.

Scripts `0`–`5` in `codes/python/machine learning/` are Iris textbook exercises — no sensor-data or anomaly-detection pipeline is implemented yet.

## Agent workflow

- **Claude (Sonnet) plans, writes, and reviews.** Opencode is no longer used; work that used to go to it is done by Claude. Claude plans code, architecture, structure, and documents, then implements them and reviews its own changes.
- Plans live in `documents/plans/` (one file per task). A plan names the files to touch, the exact changes, constraints from this file, and what "done" looks like. Implement the plan as written and flag anything that doesn't fit instead of improvising. Older plans that name Opencode as implementer are historical.
- **Paper workflow (decided 2026-12-15): Plan → Local draft with highlights → SharePoint draft (final, by the researcher).** (1) Every paper change still starts as a plan in `documents/plans/`. (2) Claude then also writes the change into the local `Thesis II Proposal Draft.docx` with a yellow highlight on every added or changed passage; save a copy first as `documents/Thesis II Proposal Draft (before <section> edit).docx`. This reverses the earlier "write draft text only when asked" rule. (3) The researcher finalizes in SharePoint, then saves the SharePoint draft over the local copy (replacing the highlights), so always re-read the local draft before editing it. Where the plan and the draft differ, the draft wins once the researcher has replaced it.
- Reviews are reported as findings (file, problem, suggested fix); don't apply review fixes silently.
- `documents/notes/` stays hand-written by the researchers only.

## Firmware overhaul (decided 2026-12-07)

- All firmware is being rewritten from scratch. **New work goes in `codes/calibration/` and `codes/experiment/` (Arduino sketches, each with its own vendored `libraries/`), the root `calibration/` (raw capture CSVs), and the root `experiment/` (schematics and notes for the new nodes).** Everything else (`codes/prototyping/`, `codes/testing/`, `mock_data/`, `designs/`, `schematics/`, etc.) is read-only reference: don't edit or build on it unless asked.
- Write new sketches only when asked; otherwise help with interfacing, wiring, review, and plans. Sketch folder name must equal the `.ino` name.
- Written so far (compiled with core 3.3.12):
  - `codes/calibration/blink_check/` — ESP32-C3 Super Mini board bring-up: blinks onboard LED on GPIO8 (active LOW; shared with vibration SDA, so no I2C here) and prints to Serial (requires `Tools > USB CDC On Boot > Enabled`).
  - `codes/calibration/mpu6050_check/` (bring-up: detects the sensor, prints 3-axis data with an OK/NO DATA/STUCK/IMPLAUSIBLE verdict; filter change not yet run on the board) and `codes/calibration/mpu6050_offset/` (offset correction; plans `documents/plans/2026-12-07_mpu6050_check_firmware.md` and `..._mpu6050_offset_firmware.md`). Schematic: `experiment/vibration_node_schematic.jpg` (+ `.svg`): TP4056, 18650, DPDT push switch, ESP32-C3 Super Mini, MPU6050.
  - `codes/calibration/airflow_check/` (2026-12-09): on serial command `s`, outputs 100 samples at 10 Hz from GPIO3 (pin volts mean/min/max, sensor volts, airspeed); `capture_airflow.ps1` in the same folder saves them to `calibration/airflow_raw_<timestamp>.csv` (default `COM11`; close Serial Monitor first). Run on the board 2026-12-09: still cups read 0.07 m/s mean (`airflow_raw_20261209_025338.csv`); household fan on fastest read 7.32 m/s mean, SD 0.62 (`..._025118.csv`). Electrical noise is small, and the output appears to update only every 2 s. Accuracy not yet validated. `codes/calibration/airflow_live/` is the continuous live view (Serial Monitor/Plotter, no command). `codes/calibration/airflow_calibration/` implements the 4-level × 30-pair Section 3.1.10.5 calibration & validation protocol on-board (`V_ref = a + b * V_raw`, Table 3.15 output, Table C pass/fail check; plan `documents/plans/2026-12-09_airflow_calibration_firmware.md`). Schematic: `experiment/airflow_node_schematic.svg` (+ `.jpg`). Plan: `documents/plans/2026-12-09_airflow_check_firmware.md`.
  - `codes/calibration/ds18b20_calibration/` (2026-12-14): 3-level (ice, normal, hot) × 30-pair calibration of probes A, B, C on the ambient node against an RS PRO RS52 (`T_ref = a + b * T_raw`); choose the level with `L1`/`L2`/`L3`; readings are RAM only, so save the Serial output. `analyze_ds18b20_calibration.R` does the final fit from the analysis-ready .xlsx. Draft Section 3.1.9.1 was rewritten to match (±1.0 °C tolerance from the RS52's listed accuracy, not confirmed from its manual; SD of probe − reference ≤ 0.2 °C). The draft says hot is about 50 °C; the run used about 60–64 °C. Plan: `documents/plans/2026-12-14_ds18b20_calibration.md`.
  - DS18B20 results (2026-12-14, `calibration/ds18b20/calibration_20261214/`): all pass. A `1.802734 + 0.977266 * raw`, B `1.865450 + 0.986412 * raw`, C `1.933318 + 0.969733 * raw`. Level 2 reading 20 was a typing error (28.00 → 28.40; original kept). Not yet in firmware. The researchers accepted the calibration (2026-12-17); no further reference-thermometer check is pending.
  - `codes/calibration/bme280_calibration/` (2026-12-14; run 2026-12-14/15, results in `calibration/bme280/calibration_20261215_classroom/`: temperature `1.342900 + 0.956360 * raw`, RH `5.390200 + 1.063710 * raw`, all levels pass; required temperature range lowered from 8 to 5 °C after the run; not yet in firmware): 3-location (conditioned room, classroom, canteen) × 30-pair calibration of BME280 temperature and RH on the ambient node, draft Section 3.1.9.2 (rewritten the same day; thermo-hygrometer model still to be filled in). Type `T RH` of the reference per reading; Wi-Fi radio on; readings are saved in flash until `reset`. Plan: `documents/plans/2026-12-14_bme280_calibration.md`.
  - `codes/calibration/sct013_calibration/` (2026-12-14; run 2026-12-15 with 10 turns and an 800/1000/1500 W load set, results in `calibration/sct013/calibration_20261215/` (`analyze_sct013_calibration.R`): `ref = -0.208 + 0.9892 * raw`, all levels pass, but the levels span only 4.0 to 6.6 A and the 2026-12-14 run (20 turns) read 13 % high at 6.4 A against 4 % here, so a wider repeat is suggested; not yet in firmware; a 300 W heat gun made the ADC clip and was dropped): no-load + three loads (about 2, 4, 6 A) × 30 readings on the current node against a Lutron CM-6156 clamp meter, the only meter available. The load wire is looped through the CM-6156 jaws (10 turns by default since 2026-12-15, `t <n>`; to be repeated with other appliances) because the meter's error is about ±1.5 A; the sketch divides the typed reading by the turns. Pass: ±10 % of reference for ≥ 95 % per level, SD ≤ 2 %; `d` runs a 30-min drift check; readings saved in flash until `reset`. The draft (3.1.9.3) still describes a power meter, the old loads and limits. The coil test lead is mains wiring for a technician to build. Plan: `documents/plans/2026-12-14_sct013_calibration_firmware.md`.
  - `codes/experiment/ambient_node/` (2026-12-18, compiled, not yet run on the board): the real ambient node (BME280 10 Hz + probes A/B/C 1 Hz at 12-bit, raw values, ESP-NOW like the test sender); the logger `codes/experiment/logger/trial_logger.py` decodes it. Plan: `documents/plans/2026-12-18_ambient_node_firmware.md`. Probe rate 1 Hz is a proposal to confirm. `codes/experiment/vibration_node/` (2026-12-18, compiled, not yet run on the board): the real vibration node (MPU6500, 100 Hz, raw int16 counts in the paper's frame, same filter and range as `mpu6050_offset`); plan `documents/plans/2026-12-18_vibration_node_firmware.md`. `codes/experiment/airflow_node/` (2026-12-18, compiled, not yet run on the board): the real airflow node (GPIO3, 10 Hz, raw uncalibrated m/s; plan `documents/plans/2026-12-18_airflow_node_firmware.md`). `codes/experiment/current_node/` (2026-12-18, compiled, not yet run on the board): the real current node (SCT-013 on GPIO1, 10 Hz raw amps, Wi-Fi to Supabase, no START mode; plan `documents/plans/2026-12-18_current_node_firmware.md`). All four real node sketches now exist and passed T4 (closed 2026-12-19; event alignment and clock drift not measured, see `calibration/espnow/T4_multi_rate_one_line.md`); the logger's `--sensor espnow` runs the three ESP-NOW nodes together.
- **The vibration sensor is an MPU6500, not an MPU6050** (`WHO_AM_I` 0x70; found and kept 2026-12-08). This overrides "MPU6050" and "44 Hz" elsewhere in this file and in the draft. Accelerometer low-pass = register 0x1D (`ACCEL_CONFIG2`) = 0x03, about 41 Hz; `setFilterBandwidth()` does not filter this chip's accelerometer. It needs the Adafruit_MPU6050 copy in `codes/calibration/libraries/` (accepts 0x70). Sketch folder names keep `mpu6050_`. Plan: `documents/plans/2026-12-08_mpu6500_filter.md`.
- Vibration accelerometer settings: **±4 g range, ~41 Hz low-pass (`ACCEL_CONFIG2` 0x1D = 0x03)** (originally planned 2026-12-07 as 44 Hz `MPU6050_BAND_44_HZ` before identifying the MPU6500), identical in the check sketch, the offset sketch, and the data-collection firmware; changing either means re-running the offset calibration. Offset procedure (proposal draft, "Offset Correction Procedure for the MPU6050 Accelerometer"): +X up, +Z outward, +Y front (the paper's frame; the chip's X and Y read negative as mounted, so firmware multiplies them by −1, 2026-12-09; plan `documents/plans/2026-12-09_mpu6050_orientation_revision.md`); 5-min warm-up; 200 samples at 100 Hz; offset = mean of each axis, so corrected X, Y and Z are all 0 at rest (the X offset includes gravity, about +9.81 m/s² after the flip); a second 200 samples as a check. It is an offset correction only (no scale or frequency validation). `documents/plans/2026-12-01_mpu6050_calibration_section.md` (six-position) is superseded.
- The old MPU6050 biases in the "Hardcoded calibration" section are superseded once the new offset run has results. The old sketches disagree with each other (±2 g vs. ±4 g, both with 21 Hz); don't copy their settings. Draft text is now written into the local draft with highlights under the paper workflow above; the researcher finalizes it in SharePoint.
- Vibration and airflow are separate ESP32-C3 nodes, because their placements clash: the MPU6050 node sits on or beside the indoor unit, and the airflow meter sits 3 m straight out from the louver (for now; changed from 5 m on 2026-12-07). The MPU6050 node goes on the right side of the unit as seen when facing it.
- Four sensor nodes (decided 2026-12-07): Ambient (BME280 + three DS18B20), Current (SCT-013), Vibration (MPU6050 only; ESP32-C3 Super Mini: SDA GPIO8, SCL GPIO9, AD0 to GND, 0x68), Airflow. One receiver.
- Airflow sensor: ready-made ZTS-3000-FSJT-V05 three-cup anemometer (not DIY), always implemented. Own 12 V DC outlet supply; ESP32-C3 on a 3.7 V cell at its 5V pin; two 10 kΩ divider on the signal; grounds joined. Validation text: `documents/draft/03_Chapter_3_1_10_5_Airflow_Sensor_Validation.docx`. The "conditional"/"if it passes validation" wording in the proposal draft is outdated; what happens to H3 if validation fails is not yet decided.
- Fault set chosen "for now" 2026-12-07, pending adviser and technician agreement (`documents/plans/2026-12-07_fault_injection_F1_F3.md`): blocked return air, reduced fan speed, loose front panel. **Reduced refrigerant is kept as a fallback fault; do not mention it as a fallback in the proposal draft or draft text.** This overrides the draft's fault list until it is updated.
- Both inverter and non-inverter split-type units are included (changed 2026-12-07; earlier non-inverter-only wording is superseded). Operating condition: cooling, 20 °C, maximum fan (except during the reduced-fan-speed fault), louver fixed with swing off, doors and windows closed; 5-min warm-up and stabilization (confirm in a pilot). Procedure text: `documents/plans/2026-12-07_experimental_procedure_3_1_10.md`.
- Data collection (`documents/plans/2026-12-07_receiver_data_collection.md`): nodes → ESP-NOW → receiver → USB → laptop Python logger → one folder of raw CSVs per trial. No database for now. Code not yet written. DS18B20 sampling rate is undecided (12-bit cannot do 10 Hz). **Updated 2026-12-15 (`documents/plans/2026-12-15_receiver_logger_and_dashboard.md`, wins over the older plan where they differ): the TFT is removed. Option A, the Python logger over USB, is built first (menu since 2026-12-19: Enter, c, l, a abort, u undo, r refetch, q; incomplete or undone trials move to an `INVALID/` folder, see `calibration/espnow/SKETCHES.md`). Option B (revised 2026-12-16; replaces the receiver soft-AP page), a view-only live dashboard served by the Python logger on the laptop at 127.0.0.1 (stdlib `http.server`, minimal HTML/CSS/JS, `--dashboard` flag), is second; Python alone reads the COM port and saves the data, the receiver has no web code, and Option B must never affect Option A. Supabase is not used now. After the thesis (decided 2026-12-17), the receiver uploads to Supabase itself; that is its purpose in the product. During the experiment/thesis the receiver does not upload: data goes over USB to the Python logger. The product has two separate dashboards: a Final Dashboard (commercial, real-time monitoring, reads Supabase) and a Setup Dashboard (admin, configures the receiver over the serial port, like a router's setup page). The ESP-NOW range and link check (the current node at the electrical panel is the risk) is on 2026-12-16.**
- Illustrations: `experiment/fault_injection_3d.html` (interactive, all candidate faults) and `experiment/fault_injection_diagram.svg`.
- Vibration needs 100 Hz sampling on a fixed 10 ms timer, accelerometer filter 0x1D = 0x03 (about 41 Hz), batched ESP-NOW packets (≤ 250 bytes), and a sequence number plus start timestamp per batch. Nodes must be time-aligned within each 60-s trial.
- The sections below that describe `codes/prototyping/` (Firmware, ESP-NOW, TFT) describe the old generation. `accel_sender` samples at ~0.33 Hz with a 21 Hz filter and is unusable for vibration.

## Start here

- No CI, tests, linter, formatter, or root package manager. Firmware verification is manual: compile/flash in Arduino IDE and watch Serial at 115200.
- Docs drift from code: `README.md` and `codes/codes_readme.md` put `now_ambient_sender` and `now_receiver_supabase` under `prototyping/` (they only exist under `testing/`) and imply an integrated receiver → TFT → Supabase pipeline. `codes/prototyping/PLAN.md` has an old receiver MAC. Trust the `.ino` files.
- Active firmware is three separate pieces: two senders + a serial-only receiver. `tft_complete` is a standalone TFT UI; ESP-NOW → Supabase upload exists only in the older `testing/now_receiver_supabase`.
- `mock_data/` is a synthetic H1 fixture, not thesis data. It is stale relative to the current design (see below): its generator/README/`run_h1a_check.py` still use 4 sensor groups (no thermal), 12 tests per unit, and `pressure`/`voltage`/`power`; the `minimum/` window CSVs lack `pressure`/`setpoint` while `ideal/` still has them. Don't copy its schema or treat its H1a output as current.

## Current data / analysis design

Read the Proposal Draft's sections 3.1.2–3.1.6 before changing features, statistics, or mock data. The files below are background and may lag behind it:

- `documents/draft/03_Chapter_3a_Data_Collection.md` — earlier sampling plan.
- `documents/draft/statistical_analysis_reference.md`, `h1b_vibration_ablation_explained.md`, `h2a_model_comparison_explained.md`, `h2b_pca_non_inferiority_explained.md` — explanations of the hypothesis tests.
- `documents/notes/statistics.md` — short working notes.

Sampling:

- 31 healthy units (fallback 20) at SBM-AVR and the College of Engineering Building; split-type only. One portable kit only (confirmed 2026-12-05), so there is no kit-ID confound check or kit-to-kit comparison; draft 3.1.4, 3.1.5 (Table 3.5), and 3.1.7 still describe two kits and need fixing.
- 6 visits per healthy unit ideal, 5 minimum; 10 trials of 60 s per visit. 10 Hz for all channels except vibration (100 Hz).
- 1–2 separate fault-injection units (campus, or residential as fallback), never used for fitting. Faults: blocked return air, reduced fan speed, loose front panel; pre/post/recovery, 10 trials each.

Key rules:

- Five sensor groups: ambient (temp + RH), thermal (inlet/outlet/coil + delta_T), current, vibration, airflow.
- 20-feature window vector: 4 ambient + 8 thermal + 3 current (mean/std/slope) + 3 vibration (RMS/kurtosis/peak frequency) + 2 airflow (mean/std). A 60-s trial = six 10-s windows.
- Exclude barometric pressure, voltage, and power. Store `setpoint` only as metadata (`setpoint_meta`) for pre/post pairing, never as a model feature.
- Window score → trial score = median of the six window scores. Hypothesis tests use trial scores; windows are correlated and are not independent samples.
- Fit the scaler, PCA, and models on healthy training windows only; split by unit, not by window.
- H1a: one-sided Wilcoxon signed-rank on post − pre, **pooled across the two injected units** (10 + 10 = 20 pairs), Holm across 5 groups × 3 faults = 15 tests. Supported only if adjusted p < 0.05 and both units' median differences are positive.
- H1b: base = ambient + thermal + current; vibration variant adds vibration; airflow is held out of both. Normalize each variant by its healthy-trial SD, then one-sided exact Wilcoxon on δ = d_vib − d_base per injected unit × fault; Holm across the 3 faults; units never pooled; at least 6 pairs needed.
- H2a (decided 2026-12; see `documents/plans/2026-12-04_statistics_conflicts_h1a_h2a.md`, which overrides the draft here until the draft is updated): threshold = 95th percentile of leave-one-unit-out healthy trial scores; FPR from nested leave-one-unit-out; 85th percentile reported only. Pass = TPR ≥ 80% and measured FPR ≤ 15% and a paired one-sided Wilcoxon p < 0.05, **pooled across the two injected units** (20 pairs; Holm across 12 model × fault tests; one significant fault type is enough for a model). TPR is pooled over both units and all three faults. Best model by pooled AUC, bootstrap interval resampling units. Orient scores so higher = more abnormal.
- H2b (decided 2026-12; see `documents/plans/2026-12-04_h2b_auc_non_inferiority.md`, which overrides the draft here until the draft is updated): PCA (≥ 95% variance) vs. full 20 features on the highest-AUC H2a model; ΔAUC = AUC_PCA − AUC_full on pre/post trials pooled over both injected units; supported only if the lower end of the 90% paired bootstrap interval (pairs resampled within unit × fault, B = 2000) is above −0.03; not supported if the upper end is below −0.03; otherwise inconclusive. TPR/FPR are descriptive. No McNemar, no Spearman ranking. `documents/draft/h2b_pca_non_inferiority_explained.md` describes an older design.
- H3 (decided 2026-12, pending adviser agreement; see `documents/plans/2026-12-04_h3_pmv_improvement.md`, which overrides the draft here until the draft is updated): one PMV value per window (ISO 7730; 1.1 met, 0.7 clo, radiant = air temperature) replaces the 4 ambient features, keeping airflow (17 features; 18 vs. 15 if the airflow sensor fails), on the highest-AUC H2a model. Room air speed per session from, in order, a low-speed thermal anemometer, the lab rotating vane if it passes a room check, or a constant 0.1 m/s; one method for the whole study. ΔAUC = AUC_PMV − AUC_raw; supported only if the lower end of the 95% paired bootstrap interval (same resampling as H2b) is above 0. TPR/FPR are descriptive.
- H4a (decided 2026-12; see `documents/plans/2026-12-05_h4_generalization_and_confounds.md`, which overrides the draft here until the draft is updated): ΔFPR = nested leave-one-unit-out FPR − in-sample FPR (final model on all healthy units against the same τ as H2a), highest-AUC H2a model; unit bootstrap, B = 2000, 90% interval; supported if upper end ≤ 5 pp, not supported if lower end > 5 pp, otherwise inconclusive.
- H4b: confound analysis, descriptive only (no pass rule): healthy visit scores against ambient temperature, RH, time of day (morning/afternoon), and site. Cooling load and time since cleaning are not measured or examined.
- Residential injected units (H2a, descriptive): compare their ambient temperature and RH with the campus healthy range, report AUC per unit, and label a unit's TPR as not attributable to the fault alone if more than 15% of its pre-injection trials exceed the threshold.

Open conflicts in the draft — ask the researchers, don't pick silently:

- Minimum visits appears as both 5 and 3; "30–40 units" still appears.
- The draft still treats airflow as conditional ("only if built", H3 tested only if it passes validation), although the sensor is now always implemented.

## Firmware (Arduino / ESP32)

- Target **ESP32-C3 Super Mini**, opened in **Arduino IDE**. No PlatformIO/CLI build. Set `Tools > USB CDC On Boot > Enabled` or `Serial` prints nothing over USB.
- Requires ESP32 Arduino core **3.x** (tested with 3.3.12): the active senders/receiver use the newer `wifi_tx_info_t` / `esp_now_recv_info_t` callback signatures, so older cores won't compile them.
- Libraries are vendored in `codes/calibration/libraries/`, `codes/experiment/libraries/`, `codes/prototyping/libraries/`, and `codes/testing/libraries/`; treat them as dependencies, not project code. Arduino resolves includes from the sketchbook, so copy or symlink the needed library into `Arduino/libraries/` (note: the MPU6500 `0x70` patch is in `codes/calibration/libraries/Adafruit_MPU6050`).
- Serial monitor **115200** for the active sketches; exceptions: `testing/BME280` (9600) and `testing/tft_custom_fonts` (250000). BME280 I2C address **`0x76`** (not Adafruit's default `0x77`). DS18B20 OneWire is **`ONE_WIRE_BUS 10`**; comments in `ambient_module_final` and `probes` say GPIO15, but the define is authoritative. Probe addresses are hardcoded in each sketch.
- **Prioritize this in any firmware work:** do **not** add BME280 barometric `pressure` or voltage/power features to Serial/CSV/ESP-NOW payloads. Analysis is current-only. Existing sketches may still print pressure or voltage until updated.

### Hardcoded calibration

These are the values in the current firmware and are **provisional**. Draft 3.1.9 defines new experiments (DS18B20, BME280, SCT-013, airflow, MPU6050 offset) whose linear fits with intercepts are to replace them. Don't change firmware constants until new results exist. Draft Chapter 4's Probe B output (1.844, 0.968) does not match the firmware value below. The ESP-NOW payloads below carry no current or airflow readings yet.

| Sensor | Formula |
|--------|---------|
| BME280 temp | `raw * 1.0294412` |
| BME280 humidity | `raw * 1.0579399` |
| Probe A | `1.701471 + 0.984997 * raw` |
| Probe B / C | `1.637417 + 0.9783362 * raw` |

The probe rows above are the old values; the 2026-12-14 DS18B20 results (see Firmware overhaul) replace them in the new firmware.

MPU6050 biases from `calibration/mpu6050/mpu6050_raw_20260713_152545.csv`:
`AX_BIAS = -0.005124`, `AY_BIAS = -0.265409`, `AZ_BIAS = 0.379842`.

### ESP-NOW — active prototype (3 boards)

- `codes/prototyping/{accel_sender, ambient_sender, receiver}/`; `ambient_module_final/` is the same sensors without wireless.
- Shared struct (`EspNowPacket`): `uint8_t type` + `float data[6]`.
  - `type=0` (accel): `data[0..2] = ax, ay, az`; rest zero.
  - `type=1` (ambient): `data[0..5] = temp, humidity, counter, probeA, probeB, probeC`.
- MACs: accel `E0:72:A1:72:22:94`, ambient `E0:72:A1:72:29:00`, receiver `E0:72:A1:6F:F8:6C`.
- Senders scan for SSID `PLDTHOMEFIBRd2228` and set the WiFi channel, but `peerInfo.channel` is hardcoded to 11 — keep the `esp_wifi_set_channel()` value and `peerInfo.channel` aligned. Send every 3 s.
- **Receive callback must stay minimal: copy the packet and set `volatile bool newDataReady`; parse/upload in `loop()`, never in the callback.**
- If packets don't arrive, check channel alignment: the receiver never calls `esp_wifi_set_channel` (`peerInfo.channel = 0`), so it listens on whatever channel it booted with.
- Flash order with one USB cable: accel sender, then ambient sender (unplug between), receiver last (leave connected for Serial).

### ESP-NOW — older testing generation

- `codes/testing/now_ambient_sender/` → `now_receiver_supabase/` uses the older `EspNowData` (no `type` field), receiver MAC `14:63:93:8C:FC:78`, and Supabase table `readings` (`temperature`, `humidity`, `counter`, `a_temp`, `b_temp`, `c_temp`).
- Do not mix the two packet structs or MAC sets. The testing receiver has hardcoded WiFi/Supabase credentials — don't copy them into new files or paste them into logs.

### TFT (removed 2026-12-15; reference only)

- `codes/prototyping/tft_complete/` is a multi-file sketch: `.ino` + `helper_functions.*` + `assets/` (RGB565) + `fonts/` (VLW).
- Documented panel is **ST7789 240×320**; touch is **XPT2046**. Pinout: TFT CS 7, RST 3, DC 2, MOSI 6, SCK 4, MISO 5; touch CS 8 (full table in `designs/tft_display/design_readme.md`).
- The vendored `libraries/TFT_eSPI/User_Setup.h` is still the stock ILI9341/ESP8266 default — don't use it to infer project driver/pins. If the display is wrong, check the `User_Setup.h` in the library copy Arduino actually compiles.
- No runtime image decoder: convert images to RGB565 PROGMEM arrays (`pushImage`). Fonts are VLW `.h` PROGMEM arrays loaded with `loadFont()`.

## Statistics tooling (decided 2026-12-11)

- **All statistical tests except AUC and other machine-learning metrics are run in R** (Wilcoxon, binomial, correlation, regression and confidence intervals, bootstrap intervals, Holm adjustment, etc.). Python stays for the ML pipeline and AUC/ML metrics. R is installed at `C:\Program Files\R\R-4.6.2\bin\Rscript.exe` (not on PATH), with tidyverse, readxl and knitr. Keep R scripts next to the data/firmware they analyze.
- **Workflow: data cleaning in Excel (raw CSV → analysis-ready .xlsx with formulas), analysis only in R**, written short and readable with tidyverse (`dplyr` pipes, `lm`, `wilcox.test`, `ggplot2`). The user also uses esquisse. Example: `calibration/airflow/calibration_20261211/airflow_calibration_20261211_analysis_ready.xlsx` + `codes/calibration/airflow_calibration/analyze_airflow_calibration.R`.
- Airflow calibration (2026-12-11): outliers are removed in Excel per level (|x − median| > 3 scaled MADs on raw and, at Levels 1–3, reference value; scaled mean absolute deviation if MAD = 0), 4 of 120 readings. Still FAIL on Table C. Details: `documents/plans/2026-12-11_airflow_validation_outcome.md`.

## Python

```
cd "codes/python/machine learning"
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r ../requirements.txt
```

- Python **3.11+**. `codes/python/requirements.txt` pins numpy/matplotlib/scikit-learn/pandas/pyserial/torch. torch is only used by `deep learning/torch_version.py` (a CUDA check); the classifiers don't need it, so a lighter `pip install numpy matplotlib scikit-learn pandas` is enough for them.
- Scripts `0`–`5` are sklearn **Iris** exercises; `pre-processing/6`–`8` use synthetic/wine data. None read ESP32/sensor data. All classifier scripts call `plt.show()`, so don't run them as a headless verification step.
- `helper.py` provides the shared `plot_decision_regions()`.
- `capture_mpu6050.py`: run alongside the `prototyping/mpu6050_calibration` sketch; it waits for the `ax_raw,...` header, captures 200 samples, and writes `mpu6050_raw_<timestamp>.csv` **to the current directory** — run it from `calibration/mpu6050/` if that's where you want the file.
- `pre-processing/8 feature_extraction` has no `.py` extension and imports `tabulate`, which is not pinned in `requirements.txt`.

## Docs and helper scripts

- `scripts/*.py` are one-off Google Docs publishers, not part of the firmware/ML workflow. They hardcode the old path `D:/School/1 Projects/thesis/thesis_roadmap.md` (old directory, lowercase filename) and load an OAuth token from `~/AppData/Local/hermes/google_token.json`; their Google API dependencies are not in `requirements.txt`. Don't run or fix them unless the task is about the docs pipeline.
- `documents/draft/` — working chapter drafts; `documents/suggestions/` — review notes; `documents/notes/` — working notes written **by hand by the researchers only; never create or edit files there** (put agent-generated material elsewhere, e.g. `documents/handoff/`). `documents/handoff/claude_web_handoff.md` — handoff from the claude.ai project; partly conflicts with the repo, so treat it as reference, not authoritative. `03_Chapter_3a_Data_Collection.md` contains only an earlier 3.1.3 sampling plan.

## Layout

- `codes/calibration/` & `codes/experiment/` — new generation calibration and experiment firmware (active development).
- `experiment/` — new node schematics (`vibration_node_schematic.*`, `airflow_node_schematic.*`) and fault injection diagrams (`fault_injection_3d.html`, `fault_injection_diagram.svg`).
- `calibration/` — raw sensor captures and analysis outputs, one folder per sensor: `airflow/checks/` (`airflow_raw_*.csv`), `airflow/calibration_20261211/` (the calibration run: raw CSV, analysis-ready .xlsx, R results and plot), `ds18b20/calibration_20261214/` (level CSVs, analysis-ready .xlsx, R results and plot), `mpu6050/` (`mpu6050_raw_*.csv`, `mpu6050_offset_*.csv`).
- `codes/prototyping/` — older 3-board prototype firmware + `tft_complete/` (read-only reference).
- `codes/testing/` — older per-component test sketches (BME280, probes, MPU6050, TFT, ESP-NOW, Supabase; read-only reference).
- `codes/python/` — ML textbook exercises (`0`–`8`), `capture_mpu6050.py`, and `deep learning/torch_version.py`.
- `mock_data/` — stale synthetic H1 fixture + `examples/` showing one 10-s window at 10 Hz (read-only reference).
- `designs/tft_display/` — TFT mockups/pinout; `schematics/` — older Fritzing/KiCad files.
- `Thesis II Proposal Draft.docx` — current proposal copy. `THESIS ROADMAP.md` — old roadmap; use the Google Doc.
