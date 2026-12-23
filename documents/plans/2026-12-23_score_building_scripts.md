# Plan: Score-building scripts (steps 1 to 5) and usage guide

Date: 2026-12-23. **Status: plan only, no script is written yet.** Hypothesis tests (H1 to H4, AUC) are a later plan.

Sources: `Thesis II Proposal Draft.docx` Sections 3.1.2, 3.1.5, 3.1.6; `documents/plans/2026-12-04_statistics_conflicts_h1a_h2a.md`.

**Superseded (2026-12-23):** for H2, build `documents/plans/H2/2026-12-23_h2_scripts.md` instead.

**Change (2026-12-23):** the five sensor-group scores (steps 3 and 5, and their columns in `trial_scores.csv`) are now built by `documents/plans/H1/2026-12-23_h1_scripts.md`. Leave them out when building these steps.

## Goal

Turn the window feature files into one row of scores per 60-s trial, for healthy and injected units, plus the thresholds and the false positive rate.

```
healthy_windows.csv ─┐
injected_windows.csv ┴─ 01_prepare ─ 02_train ─ 03_threshold ─ 04_fpr ─ 05_score_injected
```

## Files (all new)

In `codes/experiment/analysis/`:

| File | Holds |
|---|---|
| `common.py` | Feature list, sensor groups, model settings, fit and score functions, trial median, file paths |
| `01_prepare.py` to `05_score_injected.py` | One step each |
| `run_all.ps1` | Runs steps 1 to 5 in order, stops at the first failure |
| `test_analysis.py` | Tests on a small made-up data set |
| `requirements.txt` | numpy, pandas, scikit-learn |
| `README.md` | The usage guide below |

Outputs: `experiment/results/synthetic/` or `experiment/results/real/`, never mixed. Feature files and `extract_features.py` are not changed.

## Rules for every step

- A model, scaler, mean or SD is fitted on **healthy windows only**.
- A healthy unit is scored only by a fit that did not include **any** of its visits.
- Splits are by unit, never by window or trial.
- Higher score always means more abnormal.
- Trial score = median of its six window scores.
- Fixed random seed (42). A rerun on the same data gives the same output.
- The metadata columns are never model inputs.

## The steps in depth

### Step 1: `01_prepare.py` (check the data before using it)

Reads `healthy_windows.csv` and `injected_windows.csv`.

Stops with a message if:
- a file is missing or a feature column is absent;
- there is an empty or infinite feature value;
- a trial does not have exactly windows 0 to 5;
- a trial ID appears twice, or a unit appears in both files;
- there are fewer than 3 healthy units (leaving units out needs this);
- two trials share the same unit, fault, phase and `pair_id`.

Warns and continues if:
- a unit, fault and phase has other than 20 trials;
- a pre trial has no post partner;
- a feature has the same value in every healthy window.

Writes `01_healthy.csv`, `01_injected.csv`, `01_report.txt` (counts per unit, visit, fault and phase, and every warning). Read the report before going on.

### Step 2: `02_train.py` (learn what healthy looks like)

1. **Scale.** For each of the 20 features, subtract the healthy mean and divide by the healthy SD, so amps, degrees and hertz count equally.
2. **Fit four models** on all healthy windows:

| Model | Idea | Window score |
|---|---|---|
| Isolation Forest | Unusual points are separated from the rest with fewer random splits | `-score_samples` |
| One-Class SVM | Draws a boundary around the healthy points | `-decision_function` |
| GMM | Describes healthy data as a few overlapping clusters | negative log-likelihood |
| Autoencoder | Compresses 20 features and rebuilds them; rebuilds unfamiliar data badly | mean squared rebuild error |

These are the **final models**, used only for injected units (step 5).

Writes `02_models.joblib` and `02_insample_healthy.csv` (healthy trials scored by the final models; needed later for H4a, not for any threshold). Load only model files that you made yourself.

**Model settings (proposed; the draft gives none).** Agree on them before real data and do not tune them on injected units.

| Model | Settings |
|---|---|
| Isolation Forest | 200 trees, 256 samples per tree |
| One-Class SVM | RBF kernel, `gamma="scale"`, `nu=0.05` |
| GMM | full covariance, 1 to 5 clusters, chosen by BIC on the training windows of each fit |
| Autoencoder | scikit-learn `MLPRegressor`, layers 20-12-6-12-20, ReLU, Adam, 200 epochs |

### Step 3: `03_threshold.py` (set the alarm line)

The final models have seen every healthy unit, so their healthy scores look too good. Instead:

1. Leave out unit 1. Fit the scaler and models on the other 19.
2. Score unit 1.
3. Repeat for every unit. Each healthy trial now has a score from a model that never saw its unit.
4. For each model, τ95 = 95th percentile of those trial scores. τ85 is also saved, for reporting only.

It also computes the five sensor-group scores (ambient, thermal, current, vibration, airflow) the same way: the average absolute z-score of the group's features in each window, then the median.

Writes `03_healthy_scores.csv` and `03_thresholds.csv`.

### Step 4: `04_fpr.py` (how often healthy units raise a false alarm)

Flagging step 3's scores against step 3's threshold would give about 5 % by construction. So the unit being judged must also be kept out of the threshold (nested leave-one-unit-out):

1. Set unit 1 aside completely.
2. Run step 3 on the other 19 units to get a threshold without unit 1.
3. Score unit 1 with a model fitted on those 19, and flag trials above that threshold.
4. Repeat for every unit. FPR = flagged healthy trials / all healthy trials.

Leaving out units A then B gives the same fit as B then A, so each pair is fitted once: 190 fits per model for 20 units. This is the slowest step; time not measured.

Writes `04_fpr_trials.csv` (each healthy trial: score, its threshold, flagged) and `04_fpr.csv` (FPR per model and per unit, at 95 and 85).

### Step 5: `05_score_injected.py` (score the fault units)

Uses the final models from step 2 and thresholds from step 3 to score every pre, post and recovery trial. Nothing is fitted here. Group scores use the mean and SD of all healthy units.

Writes `05_injected_scores.csv` and `trial_scores.csv` (healthy from step 3 plus injected).

`trial_scores.csv`, one row per trial:

`unit_id, unit_type, visit_id, trial_id, phase, fault_type, pair_id, location, timestamp, score_ambient, score_thermal, score_current, score_vibration, score_airflow, score_iforest, score_ocsvm, score_gmm, score_autoencoder, flag_iforest, flag_ocsvm, flag_gmm, flag_autoencoder`

Flags use τ95. For healthy rows, use `04_fpr_trials.csv` for the FPR, not these flags.

## Usage guide (to become `README.md`)

### Once: install

From the repository root:

```powershell
python -m pip install -r codes/experiment/analysis/requirements.txt
```

### Before scoring

Make the feature files. Real data:

```powershell
python codes/experiment/features/extract_features.py
```

Synthetic data:

```powershell
python codes/experiment/features/make_synthetic.py
```

### Run everything in one go

```powershell
powershell -ExecutionPolicy Bypass -File codes/experiment/analysis/run_all.ps1 -Set synthetic
```

Use `-Set real` for real data. It does not extract or generate features; do that first.

### Run one step

Every script takes `--set synthetic` or `--set real` (required, so the two are never confused).

| Order | Command | Check afterwards |
|---|---|---|
| 1 | `python codes/experiment/analysis/01_prepare.py --set synthetic` | `01_report.txt`: unit and trial counts, warnings |
| 2 | `python codes/experiment/analysis/02_train.py --set synthetic` | No model failed to finish |
| 3 | `python codes/experiment/analysis/03_threshold.py --set synthetic` | Every healthy trial has 4 model scores |
| 4 | `python codes/experiment/analysis/04_fpr.py --set synthetic` | FPR per model; one unit far above the others |
| 5 | `python codes/experiment/analysis/05_score_injected.py --set synthetic` | `trial_scores.csv` has one row per trial |

### When to rerun

| What changed | Rerun from |
|---|---|
| Feature files (new trials, new calibration) | step 1 |
| Model settings | step 2 |
| Only injected trials added | step 1 (healthy results stay identical) |

Real data today has no healthy trials, so step 1 will stop with `-Set real`.

## Done when

- `run_all.ps1 -Set synthetic` finishes and writes all files above.
- `trial_scores.csv` has 1,340 rows (800 healthy + 540 injected).
- Tests show: a unit's trials never appear in its own training; in step 4 the judged unit is in neither the fit nor the threshold; changing injected data leaves thresholds unchanged; a rerun is identical.

Synthetic results only show that the scripts work. They do not go in the paper and do not justify any setting.
