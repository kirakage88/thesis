# H4 scripts

H4a: do healthy units the model has not seen raise more false alarms? H4b: do healthy scores change with
temperature, humidity, time of day or site?

Needs H2 first: `h2.py`, `H2-short.py`, then `h2.py --from F1`. From the repository root, in PowerShell:

```powershell
python codes/hypothesis/H4/h4.py --set synthetic
```

Nothing is fitted. It reads the saved scores of the best candidate, so it takes seconds.

| File | Holds |
|---|---|
| `h4a_results.txt`, `h4a_results.csv` | Both false positive rates, the gap, its 90% interval, the verdict |
| `h4a_per_unit.csv` | Flagged trials of each unit under both rates |
| `h4b_results.txt`, `h4b_results.csv` | Correlations, time of day and site, with 95% intervals (no verdict) |
| `h4b_visits.csv`, `h4b_sites.csv`, `h4b_ambient.png` | One row per visit, site medians, scatter plot |

They are in `results/H4/` (made-up data: `results/synthetic/H4/`). Use `--set real` for real data.

- Time of day uses Manila time (the timestamps are saved in UTC).
- Sites come from the `location` column and there must be exactly two names. To override, put `sites.csv`
  (`unit_id,site`) next to `healthy_windows.csv`.
- With one visit per unit, the within-unit and time-of-day items say "not possible with these visits".

Tests: `python -m unittest test_h4` inside this folder.
