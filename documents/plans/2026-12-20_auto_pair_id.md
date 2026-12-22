# Automatic pair_id in the trial logger (done 2026-12-20)

File: `codes/experiment/logger/trial_logger.py`.

- `pair_id` is no longer asked. `renumber_pairs()` sets it in each `metadata.json`: the k-th valid pre trial and the k-th valid post trial of a unit and fault are pair k (draft pairing rule).
- Healthy, recovery, incomplete and INVALID trials have a blank `pair_id`.
- Runs when a unit is opened and after a trial, undo or refetch, so earlier trials are corrected too. Only `pair_id` is changed.
