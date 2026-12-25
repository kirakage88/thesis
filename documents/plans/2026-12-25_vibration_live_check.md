# Plan: live vibration check (`vibration_live.py`)

Date: 2026-12-25. Purpose: see whether a candidate F3 change (plastic strip, weight, loose part) shows up in the vibration signal before any trial is recorded. Related: `2026-12-07_fault_injection_F1_F3.md`.

## Files

- New: `codes/experiment/logger/vibration_live.py`. No change to the logger, firmware or feature script.
- Output: `calibration/vibration_checks/<label>_<timestamp>.csv` (raw counts). Nothing goes into `experiment/data`.

## Behaviour

- Sends START through the receiver, reads only the vibration node's packets, sends ABORT at the end (at most 60 s, the node's limit).
- Live plot: X, Y, Z of the last 5 s, and the spectrum of the last 10 s; grey line = average spectrum of saved `normal` runs.
- Summary: per 10-s window, the same RMS, excess kurtosis and peak frequency as `extract_features.py`, plus the mean of each offset-corrected axis; then a table of all saved runs.

## Done when

A run with simulated receiver data produces the plot, CSV and table, and a known test frequency is reported correctly. Not tested on hardware until the researcher runs it.
