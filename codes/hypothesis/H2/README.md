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

`A*` and `B*` files are in `experiment/features/H2/` (real) or `experiment/features/synthetic/H2/`; `C*` and `E*` files are in its `original/`, `short/` or `long/` folder. `h2*` and `tuning_*` files are in the same three folders under `results/H2/` or `results/synthetic/H2/`.

Options:

- `--set real` uses the real data (run `python codes/experiment/features/extract_features.py` first).
- `--from C` starts again at a step. `--from E1` runs H2b.
- `--model iforest` runs step C for one model (`iforest`, `ocsvm`, `gmm`, `autoencoder`).
- A finished model is not repeated unless the data, its model file or `models/common.py` changed. `--rerun` repeats it; use it after editing `h2.py` itself.
- `--yes` runs without asking.

Model settings are at the top of each file in `models/`. They are proposed values, to be fixed before real data.

Needs `scikit-learn` and `torch` (`codes/python/requirements.txt`) and R with tidyverse. Tests: `python -m unittest test_h2` inside this folder.

## Hyperparameter tuning

Two more scripts take the same options as `h2.py` and run the same steps, with a grid search (57 combinations, `tuning.py`) added to step C.

| Script | When it tunes | Folder |
|---|---|---|
| `h2.py` | never (fixed settings) | `original/` |
| `H2-short.py` | once per model, on all healthy units | `short/` |
| `H2-long.py` | before every fit, on that fit's training units | `long/` |

```powershell
python codes/hypothesis/H2/H2-short.py --set synthetic
```

```powershell
python codes/hypothesis/H2/H2-long.py --set synthetic
```

### Fixed and tuned together (the eight candidates)

Run `h2.py`, then `H2-short.py`, then:

```powershell
python codes/hypothesis/H2/h2.py --set synthetic --from F1
```

Step F1 reads both runs' saved scores (nothing is fitted again) and writes one table of eight candidates, the Wilcoxon tests with Holm over 24, AUC and the verdict to `results/.../H2/combined/`. It stops if either run is missing or out of date. Then `h2.py --set synthetic --from E1` runs H2b on the highest-AUC candidate of the eight, with that candidate's settings, and writes `h2b_results.*` to `combined/`. It stops if F1 is missing or older than the scores. (`H2-short.py --from E1` still uses the best of its own four.)

`C_<model>_tuning.csv` holds every combination of every tuned fit, with its gap, the choice and the seconds spent. A stopped run goes on from it. `tuning_time_<model>.csv` is the timer (tuning time only) and `tuning_chosen_<model>.csv` counts the chosen settings. Editing `tuning.py` discards saved choices. Tests: `python -m unittest test_h2 test_tuning`.
