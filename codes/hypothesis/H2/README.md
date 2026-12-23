# H2 scripts

From the repository root, in PowerShell:

```powershell
python codes/hypothesis/H2/h2.py --set synthetic
```

It runs steps A1 to D4, pausing after each step (and after each model in step C). Press Enter to go on, `n` to stop.

| Step | Does | Saves |
|---|---|---|
| A1 | Data check | `A1_report.txt` |
| A2 | Scale | `A2_scaler.csv`, `A2_scaled_windows.csv` |
| B1 | Check the four model files | `B1_model_check.txt` |
| C | Per model: line, FPR, final model and scores, TPR | `C_<model>_*` |
| D1 | Summary | `h2a_summary.csv`, `h2a_per_unit.csv`, `h2a_ambient.csv`, `C_injected_scores.csv`, `C_insample_healthy.csv` |
| D2 | Wilcoxon (R) | `h2a_wilcoxon.csv` |
| D3 | AUC with bootstrap intervals (R) | `h2a_auc.csv`, `h2a_auc_gap.csv` |
| D4 | Verdict (R) | `h2a_results.txt` |
| E1 | PCA | `E1_pca.csv`, `E1_pca_features.csv`, `E1_pca_loadings.csv`, `E1_pca_summary.csv` (per feature) |
| E2 | Highest-AUC model on PCA features | `E2_<model>_*` |
| E3 | H2b non-inferiority (R) | `h2b_results.csv`, `h2b_results.txt` |

`A*`, `B*`, `C*` and `E*` files are in `experiment/features/H2/` (real) or `experiment/features/synthetic/H2/`. `h2*` files are in `results/H2/` or `results/synthetic/H2/`.

Options:

- `--set real` uses the real data (run `python codes/experiment/features/extract_features.py` first).
- `--from C` starts again at a step. `--from E1` runs H2b.
- `--model iforest` runs step C for one model (`iforest`, `ocsvm`, `gmm`, `autoencoder`).
- A finished model is not repeated unless the data, its model file or `models/common.py` changed. `--rerun` repeats it; use it after editing `h2.py` itself.
- `--yes` runs without asking.

Model settings are at the top of each file in `models/`. They are proposed values, to be fixed before real data.

Needs `scikit-learn` and `torch` (`codes/python/requirements.txt`) and R with tidyverse. Tests: `python -m unittest test_h2` inside this folder.

Exploratory tuning (group F of the plan) is not built.
