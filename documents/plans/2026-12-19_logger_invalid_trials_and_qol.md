# Plan: logger, INVALID folder and quality-of-life changes (2026-12-19)

File to change: `codes/experiment/logger/trial_logger.py` (plus a short note in `calibration/espnow/SKETCHES.md` and the T4/T5 docs where the menu is described). **Implemented 2026-12-19** (after T5b to T5d): Part 1 in full, plus from Part 2 the ABORT key, the receiver-unplugged handling, empty-folder fix, summary at quit and the clock warning. Decisions used: deliberate-failure trials also go to INVALID (the `--keep-incomplete` flag keeps them in place); trials with only a warning stay. Still open from Part 2: countdown line/beep, `s` status key, per-trial note, `--list`, session log, COM port auto-detect, relaxed freshness rule in `c`. Simulations: `sim_invalid.py` (8 checks) and the older four, all pass; not yet run on the board.

## Part 1. Undo a trial, and an INVALID folder

### What the researchers asked for
1. A feature to undo a trial: create an `INVALID` folder and move the trial there.
2. Move incomplete or invalid trials to the `INVALID` folder.

### Design
- **Location:** `<out>/INVALID/`, next to the trial folders (so `experiment/data/INVALID/` or `calibration/espnow/real_data_tests/<sensor>/INVALID/`). Created only when the first trial is moved. The folder keeps its original name (`trial_YYYYmmdd_HHMMSS`); on a name clash add `_2`.
- **Undo key:** new menu key `u` = "undo the last trial". It moves the most recent trial folder of this run (complete or not) to `INVALID`, asks for a one-line reason (Enter = blank), and writes `invalid_reason`, `invalid_at` and `moved_by: "undo"` into that folder's `metadata.json`. It asks `Move trial_... to INVALID? (y/N)` first, because a move is the only way a trial leaves the data folder. Pressing `u` twice moves the trial before it; nothing is ever deleted.
- **Automatic move of incomplete trials:** when a trial ends INCOMPLETE (missing samples, missing node, or a sensor problem) the logger moves it to `INVALID` right away, prints where it went, and writes `invalid_reason` (for example `missing node 4, 35/60 packets` or `probe B: no valid readings`) and `moved_by: "auto"`.
- **Exceptions that must stay out of INVALID (decide, see below):** trials that are incomplete on purpose (T4c dropout trial, T5b to T5e). Proposal: a `--keep-incomplete` flag, and the menu shows `u` regardless.
- **The diagnosis and refetch must still find them:**
  - `load_last_trial()` and `c` currently look for `trial_*/metadata.json` in the output folder. They must also look in `INVALID/`, so typing `c` after an incomplete trial still explains it.
  - `--refetch <folder>` works on a folder inside `INVALID/`. If the refetch makes the trial complete, move it back to the data folder and clear `invalid_reason` (print that it did).
  - Late current-node rows: the logger already waits up to 90 s before deciding, so a trial is moved only after that wait.
- **Empty folders:** today `run_trial` creates the folder at the start (`mkdir ... exist_ok=False`, line 563), so a stopped trial (Ctrl+C) leaves an empty folder such as `trial_20261219_030605`. Create the folder only when the first file is written, and if a trial is interrupted write what was collected or remove the empty folder.
- **Metadata:** add `invalid` (true/false) and `invalid_reason` so the analysis scripts can skip them without looking at folder names. The R and Python analysis must read only the data folder and ignore `INVALID/`.
- **Summary at quit (`q`):** print the number of complete, incomplete and invalid trials in this run and the INVALID folder path.

### Test (simulation first, as for the other logger changes)
`sim_logger.py`-style harness in the scratchpad: (a) an incomplete fake trial lands in `INVALID` with the reason and `moved_by: "auto"`; (b) `u` moves a complete trial and records the reason; (c) `c` after an automatic move still prints the diagnosis; (d) `--refetch` on a trial in `INVALID` that becomes complete moves it back; (e) an interrupted trial leaves no empty folder; (f) `--keep-incomplete` leaves an incomplete trial in place.

### To confirm with the researchers
- Move incomplete trials automatically (as asked), or only mark them and move on `u`? Proposal: automatic, as asked.
- Do the intentional-failure trials of T4c and T5 stay in the data folder (`--keep-incomplete`) or also go to `INVALID` with a reason `test: dropout`? Proposal: they go to `INVALID` too, with the reason `test: ...`, so the data folder holds only usable trials; the flag exists for anyone who wants them in place.
- Should a trial with only a sensor warning (not a failure) stay? Proposal: yes, warnings stay; only COMPLETE=false moves.

## Part 2. Quality-of-life changes (after T5)

Proposed list; the researchers choose which to build.

1. **ABORT key (`a`)**: sends ABORT to all nodes during or between trials; needed for T5e. The trial is marked aborted and moved to `INVALID` with reason `aborted`.
2. **Progress while recording:** a one-line countdown (`23 / 60 s, packets 1:14 3:56 4:14`) instead of silent waiting, plus a short beep at the end of the trial.
3. **Refetch key (`r`)** for the last trial, instead of the command line option.
4. **Time-offset warning:** print a warning when the laptop's clock is more than 0.5 s from internet time (it was 0.8 s on 2026-12-19) and suggest syncing Windows time.
5. **Automatic COM port detection** and a clear message when the port is busy (a Serial Monitor is open).
6. **Session log:** one `session_<date>.log` per run with the menu actions, trial results and warnings, written next to the data (not inside a trial folder).
7. **`s` status key:** the last trial's result and any sensor problems again, without running `c`.
8. **Per-trial notes:** optional one-line note after a trial (for example "heater on at 20 s"), saved in `metadata.json`. This would have given the clock times missing from the T4c event trials.
9. **Current node freshness rule in `c`:** accept a newest row up to about 30 s old, or show the age with a verdict of its own (`OK`, `SLOW`, `NO ROWS`), since uploads come in bursts.
10. **`--list`:** print a table of the trials in a folder (time, nodes, complete, invalid).

## Done when
Part 1: all six simulation checks pass, a real incomplete trial lands in `INVALID`, and `c` still explains it. Part 2: the chosen items are written, compiled or syntax-checked, simulated, and described in the T4/T5 docs.
