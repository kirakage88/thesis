# AGENTS.md

Bachelor's thesis — Predictive Maintenance for Coiled Evaporators: ESP32-C3 + BME280/DS18B20/MPU6050 sensors, ESP-NOW, ST7789 TFT, Supabase, and ML.

**Architecture:** unsupervised anomaly detection is primary (Autoencoder, Isolation Forest, One-Class SVM, GMM); supervised classification is secondary/conditional. `THESIS ROADMAP.md` (with a space) is the authoritative 10-phase plan. Scripts `0`–`5` in `codes/python/machine learning/` are Iris textbook exercises — no sensor-data or anomaly-detection pipeline is implemented yet.

## Agent workflow

- **Claude (Sonnet) plans and reviews; Opencode writes.** Claude plans code, architecture, structure, and documents, and reviews what Opencode produces. It does not write or edit project files unless the user says so.
- Plans live in `documents/plans/` (one file per task). A plan names the files to touch, the exact changes, constraints from this file, and what "done" looks like. Opencode implements the plan as written and flags anything that doesn't fit instead of improvising.
- Reviews are reported as findings (file, problem, suggested fix), not applied silently.
- `documents/notes/` stays hand-written by the researchers only.

## Start here

- No CI, tests, linter, formatter, or root package manager. Firmware verification is manual: compile/flash in Arduino IDE and watch Serial at 115200.
- Docs drift from code: `README.md` and `codes/codes_readme.md` put `now_ambient_sender` and `now_receiver_supabase` under `prototyping/` (they only exist under `testing/`) and imply an integrated receiver → TFT → Supabase pipeline. `codes/prototyping/PLAN.md` has an old receiver MAC. Trust the `.ino` files.
- Active firmware is three separate pieces: two senders + a serial-only receiver. `tft_complete` is a standalone TFT UI; ESP-NOW → Supabase upload exists only in the older `testing/now_receiver_supabase`.
- `mock_data/` is a synthetic H1 fixture, not thesis data. It is stale relative to the current design (see below): its generator/README/`run_h1a_check.py` still use 4 sensor groups (no thermal), 12 tests per unit, and `pressure`/`voltage`/`power`; the `minimum/` window CSVs lack `pressure`/`setpoint` while `ideal/` still has them. Don't copy its schema or treat its H1a output as current.

## Current data / analysis design

Read these before changing features, statistics, or mock data:

- `documents/draft/03_Chapter_3a_Data_Collection.md` — current sampling plan and feature exclusions.
- `documents/draft/statistical_analysis_reference.md`, `h1b_vibration_ablation_explained.md`, `h2a_model_comparison_explained.md`, `h2b_pca_non_inferiority_explained.md` — current hypothesis tests.
- `documents/notes/statistics.md` — short working notes.

Key rules:

- Five sensor groups: ambient (temp + RH), thermal (inlet/outlet/coil + delta_T), current, vibration, airflow.
- 20-feature window vector: 4 ambient + 8 thermal + 3 current (mean/std/slope) + 3 vibration (RMS/kurtosis/peak frequency) + 2 airflow (mean/std). A 60-s trial = six 10-s windows.
- Exclude barometric pressure, voltage, and power. Store `setpoint` only as metadata (`setpoint_meta`) for pre/post pairing, never as a model feature.
- Window score → trial score = median of the six window scores. Hypothesis tests use trial scores; windows are correlated and are not independent samples.
- H1a: one-sided Wilcoxon signed-rank, Holm across 5 groups × 3 faults = 15 tests per injected unit, minimum 9 pre/post pairs (8 pairs cannot clear the 0.05/15 cutoff). Analyze injected units separately; never pool.
- H1b: base = ambient + thermal + current; vibration variant adds vibration; airflow is held out of both so the comparison isolates vibration.

## Firmware (Arduino / ESP32)

- Target **ESP32-C3 Super Mini**, opened in **Arduino IDE**. No PlatformIO/CLI build.
- Requires ESP32 Arduino core **3.x**: the active senders/receiver use the newer `wifi_tx_info_t` / `esp_now_recv_info_t` callback signatures, so older cores won't compile them.
- Libraries are vendored in `codes/prototyping/libraries/` and `codes/testing/libraries/` (near-duplicate snapshots); treat them as dependencies, not project code. Arduino resolves includes from the sketchbook, so copy or symlink the needed library into `Arduino/libraries/`.
- Serial monitor **115200** for the active sketches; exceptions: `testing/BME280` (9600) and `testing/tft_custom_fonts` (250000). BME280 I2C address **`0x76`** (not Adafruit's default `0x77`). DS18B20 OneWire is **`ONE_WIRE_BUS 10`**; comments in `ambient_module_final` and `probes` say GPIO15, but the define is authoritative. Probe addresses are hardcoded in each sketch.
- **Prioritize this in any firmware work:** do **not** add BME280 barometric `pressure` or voltage/power features to Serial/CSV/ESP-NOW payloads. Analysis is current-only. Existing sketches may still print pressure or voltage until updated.

### Hardcoded calibration

| Sensor | Formula |
|--------|---------|
| BME280 temp | `raw * 1.0294412` |
| BME280 humidity | `raw * 1.0579399` |
| Probe A | `1.701471 + 0.984997 * raw` |
| Probe B / C | `1.637417 + 0.9783362 * raw` |

MPU6050 biases from `calibration/mpu6050_raw_20260713_152545.csv`:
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

### TFT

- `codes/prototyping/tft_complete/` is a multi-file sketch: `.ino` + `helper_functions.*` + `assets/` (RGB565) + `fonts/` (VLW).
- Documented panel is **ST7789 240×320**; touch is **XPT2046**. Pinout: TFT CS 7, RST 3, DC 2, MOSI 6, SCK 4, MISO 5; touch CS 8 (full table in `designs/tft_display/design_readme.md`).
- The vendored `libraries/TFT_eSPI/User_Setup.h` is still the stock ILI9341/ESP8266 default — don't use it to infer project driver/pins. If the display is wrong, check the `User_Setup.h` in the library copy Arduino actually compiles.
- No runtime image decoder: convert images to RGB565 PROGMEM arrays (`pushImage`). Fonts are VLW `.h` PROGMEM arrays loaded with `loadFont()`.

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
- `capture_mpu6050.py`: run alongside the `prototyping/mpu6050_calibration` sketch; it waits for the `ax_raw,...` header, captures 200 samples, and writes `mpu6050_raw_<timestamp>.csv` **to the current directory** — run it from `calibration/` if that's where you want the file.
- `pre-processing/8 feature_extraction` has no `.py` extension and imports `tabulate`, which is not pinned in `requirements.txt`.

## Docs and helper scripts

- `scripts/*.py` are one-off Google Docs publishers, not part of the firmware/ML workflow. They hardcode the old path `D:/School/1 Projects/thesis/thesis_roadmap.md` (old directory, lowercase filename) and load an OAuth token from `~/AppData/Local/hermes/google_token.json`; their Google API dependencies are not in `requirements.txt`. Don't run or fix them unless the task is about the docs pipeline.
- `documents/draft/` — working chapter drafts; `documents/original/` — baseline copies; `documents/suggestions/` — review notes; `documents/notes/` — working notes written **by hand by the researchers only; never create or edit files there** (put agent-generated material elsewhere, e.g. `documents/handoff/`). `documents/handoff/claude_web_handoff.md` — handoff from the claude.ai project; partly conflicts with the repo, so treat it as reference, not authoritative. `03_Chapter_3a_Data_Collection.md` currently contains only the updated 3.1.3 sampling plan; the rest of Chapter 3a still lives in `documents/original/` and needs reconciliation.

## Layout

- `codes/prototyping/` — active 3-board firmware + `tft_complete/`.
- `codes/testing/` — per-component sketches (BME280, probes, MPU6050, TFT, ESP-NOW, Supabase).
- `codes/python/` — ML exercises; `deep learning/torch_version.py` is a CUDA check only.
- `mock_data/` — synthetic H1 fixture + `examples/` showing one 10-s window at 10 Hz.
- `calibration/` — MPU6050 raw capture.
- `designs/tft_display/` — TFT mockups/pinout; `schematics/` — Fritzing/KiCad.
- `THESIS ROADMAP.md` — authoritative plan.
