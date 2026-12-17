# Plan: DS18B20 probe calibration (firmware and draft Section 3.1.9.1), 2026-12-14

## Decisions

- Three levels: ice (about 0 °C), normal (room temperature), hot (about 50 °C). Requested by the researchers.
- All three probes (A, B, C) are calibrated together in one session, each with its own equation.
- Reference: RS PRO RS52 thermometer with a type K probe. Retailer listings mostly give ±1 K (some differ); the official datasheet was not retrieved. **Confirm on the unit's manual or calibration certificate.**
- 30 paired readings per level, spaced 10-15 s apart (90 per probe).
- Regression on all paired readings: `T_ref = a + b * T_raw`, per probe.
- No independent validation level, so corrected errors are a check only (same position as the BME280 section).
- Provisional criteria: corrected error within ±1.0 °C (the reference's own limit) for at least 95 % of readings at each level; SD of the paired difference (raw - reference) at most 0.2 °C at each level. The difference is used because water temperature drifts, especially when hot.

## Firmware

**File:** `codes/calibration/ds18b20_calibration/ds18b20_calibration.ino` (ambient node: ESP32-C3 Super Mini, DS18B20 data GPIO10 with 4.7k pull-up, probe addresses as in `ambient_check`; 12-bit).

Commands (Serial Monitor, 115200, Newline): `<number>` record one paired reading (all three probes); `m` live readings on/off; `u` undo; `L1`/`L2`/`L3` choose the level (required before recording; no automatic advance); `clear`; `s` status; `c` compute; `reset`.

A reading is stored only if all three probes answer. `c` prints the data table, per-level statistics, a, b, R², the verdict per probe, and paste-ready constants.

**Done when:** it compiles with ESP32 core 3.x.

## Draft

Rewrite Section 3.1.9.1 of `Thesis II Proposal Draft.docx` (body only, through Table 3.11), with changed text highlighted yellow. No other section is edited.
