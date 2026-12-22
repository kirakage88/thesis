# Plan: Synthetic feature data

Date: 2026-12-20. Purpose: test the scoring pipeline and the R tests before real data exist. **Results from this data mean nothing about detection and must not go into the paper.**

## Files

- `codes/experiment/features/make_synthetic.py` (new), `test_make_synthetic.py` (new).
- Output: `experiment/features/synthetic/healthy_windows.csv`, `injected_windows.csv`, `synthetic_settings.json`. Same columns as `extract_features.py`. The real feature files are not touched.

## Reference

`experiment/features/injected_windows.csv`, unit INJ-1, visit 1, leaving out the first 4 trials (not stabilized). Its mean is the baseline; whole trials of its window-to-window residuals are resampled, which keeps the relations between features.

## Design

- Healthy: 20 units `SYN-H01`..`SYN-H20` x 2 visits x 20 trials = 4,800 windows. Second round in reverse order.
- Injected: 3 units `INJ-SYN1`..`3` x 3 faults x pre/post/recovery x 20 trials = 3,240 windows. Phases of one fault share a visit; `pair_id` 1..20 pairs pre and post.
- `delta_t_mean` = inlet - outlet. Spreads, RH and speed are kept in physical limits. Seeded, so a rerun is identical.

## Assumed, not measured

- Unit-to-unit and visit-to-visit offsets (only one unit has been recorded).
- Fault effects, applied to `post` only; `--strength` scales them (0 = no fault). The real effects may be smaller, different or absent.

## Done when

The tests pass, row counts match the design, columns match the extractor, and `--strength 0` leaves post equal in distribution to pre.
