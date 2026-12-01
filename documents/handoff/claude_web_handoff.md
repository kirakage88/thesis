# CLAUDE.md — ME 65 Thesis: Predictive Maintenance for Coiled Evaporators

Handoff from the claude.ai "Thesis" project. Read this first, then verify against the repo. **The repo is the source of truth; where it disagrees with this file, trust the repo and tell Kira.**

## 0. First steps (do these before editing anything)

1. Map the repo (`git status`, tree of top 3 levels). Compare against the "Known files" list below and report what's missing or extra.
2. Read `THESIS_ROADMAP.md`, `statistics.md` and `h1b_vibration_ablation_explained.md` if they exist. They are the most current planning docs.
3. Check for stale content (see "Known stale spots"). Do not silently "fix" scientific decisions. Flag them.
4. Ask Kira before any bulk rename, restructure, or deletion. Prefer minimal diffs.

## 1. Who and what

- **User:** Kira, 3rd-year BSME at Xavier University. Group thesis for ME 65 with JRP (John Ronald Pacaldo), CBA (Collin Brandon Asio), SFS (Simon France Sulibio). Task ownership is split among them in the roadmap, so don't overwrite someone else's section without asking.
- **Title:** "Predictive Maintenance for Coiled Evaporators"
- **Idea:** Non-invasive external sensors (temperature, electrical, vibration; no evaporator access) detect anomalous operating behavior in split-type AC units. It is a *complementary triage tool* alongside the existing preventive maintenance (cleaning every 3-4 months). It does not replace PM. It is framed as a proof of concept for Xavier's "Campus of the Future" initiative.
- **Scope:** split-type AC units (compressor type or inverter-ness doesn't matter). Sites: SBM-AVR, College of Engineering, Faber Hall. Target 30-40 units (start with ~20), plus ~5 held-out units for generalization.
- **Files on Kira's machine:** `D:\School\1 Projects\ME 65` (Windows paths; mind backslashes and spaces in `1 Projects`).

## 2. Decisions already made (do not relitigate without asking)

| Topic | Decision |
|---|---|
| Approach | **Unsupervised anomaly detection is primary.** Reason: only 13 known-problem units out of 2,599 campus-wide (~2023 records), far too few labels. |
| Supervised models | RF / XGBoost / RBF-SVM **dropped** (labeling and sample-size burden). |
| Primary models | Autoencoder (PyTorch, reconstruction error), Isolation Forest, One-Class SVM, GMM. Comparison shortlist also names LOF, LSTM-AE, and Z-score baseline. |
| Vibration pipeline | MPU6050 FFT spectrograms into a convolutional autoencoder (MobileNetV2 encoder, ImageNet-pretrained). Its reconstruction error or latent vector feeds the main models. Fallback: tabular stats (RMS, kurtosis, peak freq). |
| Validation | **2 layers only:** (1) controlled fault injection with pre/post/recovery; (2) confound verification (ambient, time-since-cleaning, kit ID, location). Retrospective, technician spot-check and maintenance-reset layers were cut. |
| Known risk | If PPO denies fault-injection permission, there's no fallback validation layer. |
| Current sensing | SCT-013 split-core CT (30A/1V) at breaker panels. **Replaces ACS712 + ZMPT101B; voltage sensing dropped.** Most units are hardwired. |
| Stack | Python 3.11+, scikit-learn, PyTorch, Streamlit dashboard, SQLite (`anomalies.db`), watchdog file-trigger pipeline, joblib `.pkl` (sklearn) and `torch.save` `.pth` (AE) — **two separate model-loading paths**. Optional nightly Supabase backup. |

### Hypotheses (final)

- **RQ1**: which non-invasive measurements best discriminate normal vs degraded.
  - **H1a (gating):** a unit's pre-injection vs post-injection readings differ for at least one sensor group. One-sided Wilcoxon signed-rank, Holm-corrected.
  - **H1b:** vibration adds value over ambient+thermal+current (airflow excluded from both). 3 Wilcoxon tests (one per fault) with Holm.
- **RQ2**: which unsupervised model best finds injected faults.
  - **H2a:** TPR >= 80% on injected faults (primary model selection by pooled AUC).
  - **H2b:** PCA-reduced features equivalent to the full set (McNemar, p > 0.05).
- **RQ3 (conditional on DIY airflow sensor):** PMV composite metric vs raw environmental features. H3 test undecided; confirm with adviser.
- **RQ4:** Leave-One-Unit-Out generalization, within 5 pp of in-sample (H4a; threshold to be confirmed with adviser).
- Old H4a/H4b (confound-correlation hypotheses) are **dropped**.

### Statistics conventions (from `statistics.md`)

- Sign convention is **post - pre** everywhere.
- Standardize with the **healthy mean and SD**; use absolute z-scores.
- H1a/H1b use only the faulty set; 10 pairs per test official. H1a is 5 sensor groups x 3 faults = 15 tests, Holm across them.
- H1b: trial = 6 ten-second windows, trial score = median of window scores, each variant's trial scores divided by its healthy-trial SD. Window scores use group-level averaging (mean |z| within each group, then across groups). Paired bootstrap was dropped; Wilcoxon only. Isolation Forest is a robustness check.
- H2a thresholds come from held-out healthy trials at the 95th and 85th percentiles (5% and 15% FPR). The confusion matrix uses 10 pre trials as negatives and 10 post trials as positives per unit x fault. Healthy trials are used only to set the threshold. Holm across 12 model x fault tests per injected unit.
- Injected anomalies are used **only at scoring/evaluation, never in training**. Thresholds are set from the reconstruction-error distribution on assumed-normal data. Standardize and PCA are fit on normal-only data.

## 3. Hardware and firmware

- 2x Thermal Node: ESP32-C3, BME280 (I2C 0x76), 3x DS18B20 (OneWire GPIO10: inlet / outlet / coil).
- 2x Electrical/Vibration Node: ESP32-C3, SCT-013 CT, MPU6050.
- 2x Master ESP32 receivers: ESP-NOW to Serial to CSV to preprocessing. Optional ST7789 240x320 TFT.
- MPU6050 bias offsets: AX=-0.005124, AY=-0.265409, AZ=0.379842.
- MACs: Sender1 `E0:72:A1:72:22:94`, Sender2 `E0:72:A1:72:29:00`, Receiver `E0:72:A1:6F:F8:6C`. Fallback Wi-Fi channel 11. **Don't hardcode Wi-Fi credentials into committed files** (use a gitignored config header).
- Firmware: `now_sender_web.ino`, `now_receiver_web.ino` (working, BME280, smart channel matching); `now_receiver_supabase.ino` (in progress; Supabase HTTP POST still needs completing and testing).
- Sampling: 10 Hz for slow sensors, 100 Hz for MPU6050 (to spectrograms). Per visit: 10 trials/unit, 1 min each.
- Deployment: 2 portable kits rotating weekly across units, 6-month collection.

## 4. Phases (status as of last sync, 2026-11-24)

Ten phases: paper overhaul (Ch1), hardware prototyping, lit review, sensor calibration, methodology writing, 6-month field collection + fault injection, vibration CNN, unsupervised training + hypothesis tests, deployment (Streamlit + scoring pipeline), finalization. Site inspection was planned Oct 22-28, 2026 (list and code all units, plot on PPO floor plan, choose >= 20 experiment units + ~5 held out). Milestone dates are still unset in the roadmap. Check git log and the roadmap for actual current status.

## 5. Known stale spots (flag, then fix only with Kira's OK)

1. **Phase 8 wording** in the roadmap still names the old H1a/H1b/H2a/H2b/H4a/H4b set and "5 validation layers". Needs to match the final list above.
2. **"5 layers" / "4 layers"** may still appear in paper chapters. The final is **2 layers**.
3. Per-visit sampling line may still mention **ACS712/ZMPT101B**. Current sensor is SCT-013 only.
4. The risk-registry confound entry no longer ties to a numbered hypothesis (undecided whether that matters).
5. The original project description mentioned FastAPI, React, a TFT-first master, CNN camera detection, and "inverter" units. **That is outdated.** The current stack is Streamlit + SQLite and scope is any split-type unit.
6. `H3` and `H4a` thresholds are placeholders pending adviser confirmation. Don't present them as final.

## 6. How Kira likes to work

- Concise, structured responses: tables, code, small diagrams over long prose. Expect concise replies back.
- ELI5 / analogy-first explanations for ML concepts, not math formalism, when she's learning something.
- She actively fact-checks. Say what you verified vs. assumed, and surface uncertainty.
- Sequential learner: confirm prerequisites before jumping ahead (current ML study: CNNs, then autoencoders).
- Writing for the paper: when editing a group-drafted section, add items individually before merging into a paragraph (a groupmate asked for this).

## 7. Working rules for this repo

- Read before editing; make minimal, reviewable diffs; one logical change per commit.
- Never commit secrets (Wi-Fi SSID/password, Supabase URL/keys, `.env`). Check `.gitignore` first.
- Don't commit raw sensor CSVs, trained models (`.pkl` / `.pth`) or generated spectrograms unless the repo already tracks them; suggest LFS or gitignore instead.
- Keep statistics code consistent with the conventions in section 2. Add a seed everywhere randomness appears (IF, GMM, AE init, splits) so thesis results are reproducible.
- Keep the two model-loading paths separate and wrapped in one inference interface.
- When code changes a number, hypothesis, or method that appears in the paper, list which chapter or section needs updating. Don't edit the manuscript unprompted.
- Run any script or tests you write before reporting done. If hardware is needed, say so rather than faking output.

## 8. Good first tasks once oriented

1. Produce a repo map and a gap report against this file.
2. Fix the stale spots in section 5 (after approval).
3. Finish and test `now_receiver_supabase.ino` (or decide to drop it in favor of the Serial to CSV path).
4. Scaffold or audit the pipeline: ingest, clean, features, standardize/PCA (normal-only), models, scoring, stats tests per section 2.
