# Plan: logger saves trials in one folder per unit_id

Date: 2026-12-19. File: `codes/experiment/logger/trial_logger.py` (only this file).

## Behavior

- The logger asks for `unit_id` first (or takes `--unit-id`). Allowed characters: letters, digits, `.`, `_`, `-` (spaces become `_`; anything else is refused). `INVALID` and names starting with `trial_` are refused.
- `<data folder>/<unit_id>/` is created at once. If a folder with the same name in another letter case exists (Windows treats them as one), that folder is reused.
- All trials of that unit, and its own `INVALID/` folder, go inside it. Trial folders keep the name `trial_<timestamp>`.
- If the unit folder already holds trials (an earlier session), the logger lists them by visit_id / phase / fault_type with valid and INVALID counts and dates, then asks whether to continue the last visit or start a new one. The suggested visit_id is the next number.
- `unit_type` and `location` default to the unit's earlier values (Enter keeps them); a different value prints a note. When continuing a visit, the other fields default to the last values too.
- Every trial's metadata gets a `session_id` (the logger run's start time), so different sessions on one unit can be told apart.
- After each complete trial the logger prints "n of 20 valid" for that visit (20 for healthy visits, 10 for an injection phase) and says when it is complete.
- New menu key `n` = switch to another unit without restarting.
- `load_last_trial` also searches the unit subfolders, so diagnosis after a restart still finds the newest trial.
- A blank unit_id (Enter) creates no folder: trials are saved in the data folder itself, as before, and no unit summary or count is shown.
- `--t4a`/`--sensor` test runs without `--unit-id` are unchanged (no unit folder).

## Not changed

Trial file formats, checks, undo/refetch logic and the INVALID rules. Existing trials in `experiment/data/` stay where they are; the logger does not move them.

## Done when

Two simulated sessions on the same unit_id show the earlier trials, suggest visit 2, and save into the same folder; a different unit_id creates its own folder; `python -m py_compile` passes.
