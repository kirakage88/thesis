# H1 script

From the repository root, in PowerShell:

```powershell
python codes/hypothesis/H1/h1.py --set synthetic
```

It runs one step, lists the files it saved and asks `Continue to step N? [Y/n]`. Press Enter to go on, `n` to stop.

| Step | Saves |
|---|---|
| 1. z scores | `01_healthy_stats.csv`, `01_zscores.csv` |
| 2. trial scores | `02_trial_scores.csv` |
| 3. pairing and pooling | `03_h1a_pairs.csv`, `03_h1b_pairs.csv`, `03_h1b_sigma.csv`, `03_warnings.txt` |
| 4. tests (R, `h1_tests.R`) | `h1_results.txt`, `h1a_results.csv`, `h1a_per_unit.csv`, `h1b_results.csv`, `h1_normality.csv` (Shapiro-Wilk, reported only) |

Steps 1 to 3 save in `experiment/features/H1/` (real) or `experiment/features/synthetic/H1/`; step 4 saves in `results/H1/` or `results/synthetic/H1/`.

- `--set real` uses the real data (run `python codes/experiment/features/extract_features.py` first). Step 1 stops until healthy trials exist.
- `--from 3` starts again at step 3, using the files already saved.
- `--yes` runs all steps without asking.
- Tests: `python -m unittest test_h1` inside this folder.
