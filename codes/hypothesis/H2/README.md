# H2 scripts

From the repository root, in PowerShell:

```powershell
python codes/hypothesis/H2/h2.py --set synthetic
```

This one command gives the H2a result. It runs steps A1 to D4, pausing after each step. Press Enter to go on, `n` to stop. Step C runs all eight candidates without pausing: the four models with fixed settings and with tuned settings.

| Step | Does | Saves |
|---|---|---|
| A1 | Data check | `A1_report.txt` |
| A2 | Scale | `A2_scaler.csv`, `A2_scaled_windows.csv` |
| B1 | Check the four model files | `B1_model_check.txt` |
| C | Eight candidates: line, FPR, final model and scores, TPR. Lists the settings used | `C_<model>_*` in `original/` (fixed) and `short/` (tuned) |
| D1 | Summary of the eight | `h2a_summary.csv`, `h2a_per_unit.csv`, `h2a_ambient.csv`, `C_injected_scores.csv`, `C_insample_healthy.csv` |
| D2 | Wilcoxon, Holm over 24 (R) | `h2a_wilcoxon.csv` |
| D3 | AUC with bootstrap intervals (R) | `h2a_auc.csv`, `h2a_auc_gap.csv` |
| D4 | Verdict (R) | `h2a_results.txt` |
| E1 | PCA | `E1_pca.csv`, `E1_pca_features.csv`, `E1_pca_loadings.csv`, `E1_pca_summary.csv` (per feature) |
| E2 | Highest-AUC candidate on PCA features | `E2_<model>_*` |
| E3 | H2b non-inferiority (R) | `h2b_results.csv`, `h2b_results.txt` |

Then, for H2b:

```powershell
python codes/hypothesis/H2/h2.py --set synthetic --from E1
```

It uses the highest-AUC candidate of the eight, with that candidate's settings. It stops if D4 has not been run or is older than the scores.

**Results for the paper** (`h2a_*`, `h2b_*`) are in `results/H2/combined/` or `results/synthetic/H2/combined/`. `A*` and `B*` files are in `experiment/features/H2/` (real) or `experiment/features/synthetic/H2/`; `C*` and `E*` files are in its `original/`, `short/` or `combined/` folder. `tuning_*` files are in `results/.../H2/short/`.

Options:

- `--set real` uses the real data (run `python codes/experiment/features/extract_features.py` first).
- `--from C` starts again at a step. `--from E1` runs H2b.
- `--model iforest` runs step C for one model, fixed and tuned (`iforest`, `ocsvm`, `gmm`, `autoencoder`).
- A finished model is not repeated unless the data, its model file or `models/common.py` changed. `--rerun` repeats it; use it after editing `h2.py` itself.
- `--yes` runs without asking.

Model settings are at the top of each file in `models/`. They are proposed values, to be fixed before real data.

Needs `scikit-learn` and `torch` (`codes/python/requirements.txt`) and R with tidyverse. Tests: `python -m unittest test_h2` inside this folder.

## Hyperparameter tuning

The tuned candidates use a grid search (57 combinations, `tuning.py`), once per model on all healthy units. `h2.py` runs it inside step C.

`H2-short.py` (tuned once) and `H2-long.py` (tuned before every fit, on that fit's training units) take the same options and compare their own four models only, in `short/` and `long/`. Neither is needed for the thesis run.

```powershell
python codes/hypothesis/H2/H2-long.py --set synthetic
```

`C_<model>_tuning.csv` holds every combination of every tuned fit, with its gap, the choice and the seconds spent. A stopped run goes on from it. `tuning_time_<model>.csv` is the timer (tuning time only) and `tuning_chosen_<model>.csv` counts the chosen settings. Editing `tuning.py` discards saved choices. Tests: `python -m unittest test_h2 test_tuning`.
