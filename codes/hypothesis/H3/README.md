# H3 scripts

Does one PMV value in place of the four ambient features improve detection?

Needs H2 first: `h2.py`, `H2-short.py`, then `h2.py --from F1`. From the repository root, in PowerShell:

```powershell
python codes/hypothesis/H3/h3.py --set synthetic --air-speed constant
```

| Step | Does | Saves |
|---|---|---|
| 1 | One PMV value per window | `H3_pmv_windows.csv`, `H3_pmv_summary.csv`, `H3_air_speed.csv` |
| 2 | The best candidate with 17 features: line, FPR, final model, TPR | `H3_<model>_*` |
| 3 | Clothing 0.5 and 1.0 clo; constant 0.1 m/s if speed was measured | `H3_sensitivity_*` |
| 4 | AUC difference, 95% paired bootstrap, verdict (R) | `h3_results.txt`, `h3_*.csv` |

`H3_*` files are in `experiment/features/H3/` and `h3_*` files in `results/H3/` (made-up data:
`experiment/features/synthetic/H3/` and `results/synthetic/H3/`).

Options:

- `--set real` uses the real data.
- `--air-speed column` uses the measured `room_air_speed` of every trial and stops if one is blank.
  `--air-speed constant` uses 0.1 m/s. There is no default: one method is used for the whole study.
- `--yes` runs without asking. `--rerun` fits the PMV version again.

The raw version is the saved H2 scores. A tuned candidate keeps the settings `H2-short.py` chose. Nothing
in the H2 folders is changed. The synthetic data has no room air speed, so use `constant` with it.

Needs `pythermalcomfort` (`codes/python/requirements.txt`). Tests: `python -m unittest test_h3` inside
this folder.
