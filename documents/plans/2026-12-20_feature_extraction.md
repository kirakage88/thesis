# Plan: Feature extraction script (2026-12-20)

**Status:** implemented 2026-12-20; passes on made-up trials, not yet run on a real trial. Open points are listed under "Open items".

## Goal

Turn every saved trial into window-level rows of the 20 features of draft Table 3.1, as the two window tables of draft Table 3.3.

## Files

| File | Purpose |
|---|---|
| `codes/experiment/features/extract_features.py` | the script (numpy, pandas) |
| `codes/experiment/features/calibration.json` | calibration constants and probe roles |
| `codes/experiment/features/test_extract_features.py` | checks on made-up trials |

No existing file is edited.

## Usage

```
python extract_features.py                  # every unit, rebuilds all outputs
python extract_features.py --unit S107-1    # check one unit; outputs get the suffix _S107-1
python extract_features.py --data <folder> --out <folder>
```

Defaults: `--data experiment/data`, `--out experiment/features` (both from the repo root).

## Input

`<data>/<unit_id>/trial_*/` holding `ambient.csv`, `probes.csv`, `current.csv`, `vibration.csv`, `airflow.csv`, `metadata.json`. `line.csv`, `INVALID/` and any other file are ignored. `unit_id` and all labels come from `metadata.json`, not from folder names. Raw files are never written to.

## Calibration (`calibration.json`), applied to each reading

| Channel | Corrected value | Source |
|---|---|---|
| Ambient temperature | `1.342900 + 0.956360 * raw` | BME280, classroom run |
| RH | `5.390200 + 1.063710 * raw` | BME280, classroom run |
| Probe A | `1.802734 + 0.977266 * raw` | DS18B20, 2026-12-14 |
| Probe B | `1.865450 + 0.986412 * raw` | DS18B20, 2026-12-14 |
| Probe C | `1.933318 + 0.969733 * raw` | DS18B20, 2026-12-14 |
| Current (A) | `-0.208 + 0.9892 * raw` | SCT-013, 2026-12-15 |
| Vibration (m/s²) | `counts / 8192 * 9.80665 - offset`; offsets X 9.647741, Y 0.078620, Z 0.043850 | MPU6500, 2026-12-09 |
| Airflow (m/s) | raw, no correction | `2026-12-11_airflow_validation_outcome.md` |

The signs of X and Y are already flipped by the node firmware; do not flip them again.

`calibration.json` also holds `probe_roles` (`inlet`, `outlet`, `coil` → `A`/`B`/`C`). Set to inlet = C, outlet = A, coil = B (researchers, 2026-12-21; earlier values on 2026-12-20 are superseded). The script stops with a message if the three are missing or not different.

## Windows

- Six windows per trial, `window_index` 0 to 5.
- 10 Hz files: `sample // 100`. Vibration: `sample // 1000`.
- Probes: `t_ms // 10000`, keeping `0 <= t_ms < 60000`.
- Invalid (NaN) readings are ignored. A window with fewer than 2 valid readings in any channel skips the whole trial.

## Features (column order fixed)

| Columns | Definition |
|---|---|
| `ambient_temp_mean`, `ambient_temp_std`, `ambient_rh_mean`, `ambient_rh_std` | mean and sample SD (ddof = 1) |
| `inlet_temp_mean`, `inlet_temp_std`, `outlet_temp_mean`, `outlet_temp_std`, `coil_temp_mean`, `coil_temp_std` | mean and sample SD |
| `delta_t_mean`, `delta_t_std` | inlet − outlet, paired on the same probe reading |
| `current_mean`, `current_std`, `current_slope` | slope = least-squares line against time, A/s |
| `vib_rms`, `vib_kurtosis`, `vib_peak_freq` | see below |
| `airflow_mean`, `airflow_std` | mean and sample SD |

**Vibration (proposed; the draft does not say how to combine the axes).** Per window, subtract each axis's mean.
- `vib_rms` = sqrt(mean(x² + y² + z²)).
- `vib_peak_freq` = frequency of the largest value of the three summed power spectra, 0 Hz excluded (0.1 Hz resolution).
- `vib_kurtosis` = excess kurtosis of the axis with the largest variance in that window.

## Metadata columns (draft Table 3.2)

`unit_id, unit_type, visit_id, trial_id, window_index, phase, fault_type, pair_id, timestamp, location, setpoint_meta, room_air_speed, room_air_speed_method`

- `trial_id` = `<unit_id>/<trial folder name>` (the logger's numeric ID is not unique).
- `timestamp` = `start_utc`.
- `unit_type` comes from the unit ID: IDs starting with `INJ-` (any letter case) are `injected` (`INJ-1`, `INJ-2`, ...); all others are `healthy`. A typed `unit_type` of `healthy` or `injected` that contradicts the ID skips the trial; any other typed value is ignored.
- The number of healthy or injected units is not fixed in the script.
- Healthy trials: a blank `phase` becomes `normal` and a blank `fault_type` becomes `none`.
- Injected trials: `phase` must be `pre`, `post` or `recovery`, and `fault_type` one of `blocked_return_air`, `reduced_fan_speed`, `loose_front_panel`; otherwise skipped.

## Output (`experiment/features/`)

| File | Contents |
|---|---|
| `healthy_windows.csv` | windows of healthy units (all units together) |
| `injected_windows.csv` | windows of injected units |
| `skipped.csv` | `unit_id, trial folder, reason` |
| `constants_used.json` | copy of `calibration.json` and the run time |

Every run rebuilds all files; nothing is appended. Rows are sorted by `unit_id`, trial folder, `window_index`.

## Skip a trial when

`invalid` is true, `complete` is false, `fake_data` is true, `unit_id` is blank, a sensor file is missing or short, a label is wrong (above), or a window lacks readings. At the end, print trials read, rows written per file, and trials skipped.

## Constraints

- No pressure, voltage or power features.
- No scaling, PCA, models, trial scores or PMV here.

## Done when

- A made-up trial with known signals gives the expected 6 rows (for example: a current ramp returns its slope, a 25 Hz sine returns 25.0 Hz).
- Skip cases appear in `skipped.csv` with the right reason.
- Running twice gives identical window tables.
- One real trial from the pilot runs through and its values look physically reasonable.

## Open items

1. **Vibration rule:** confirm or change the proposal above; the draft then needs one sentence saying it.
2. **Unit list (tentative):** unit names and the number of injected units are not final. `E101-1` appears twice in `Site Inspection Thesis.xlsx`; rename one before collection.
