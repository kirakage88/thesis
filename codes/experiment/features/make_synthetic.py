"""Synthetic feature data for testing the pipeline. Plan: documents/plans/2026-12-20_synthetic_data.md

    python make_synthetic.py                  writes to experiment/features/synthetic/
    python make_synthetic.py --strength 0     no fault effect (post looks like pre)

NOT REAL DATA. Unit spreads and fault effects are assumptions; results from it say nothing about detection.
"""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from extract_features import FAULTS, FEATURE_COLUMNS, META_COLUMNS, PHASES, REPO

SKIP_FIRST = 4  # first trials of each visit, recorded before the unit had settled
HEALTHY_UNITS, INJECTED_UNITS, TRIALS = 20, 3, 20
MANILA = timezone(timedelta(hours=8))

# SD of the offset between units (assumed). A visit gets half of it.
UNIT_SD = {"ambient_temp_mean": 1.0, "ambient_rh_mean": 4.0, "inlet_temp_mean": 1.2, "outlet_temp_mean": 1.2,
           "coil_temp_mean": 1.0, "current_mean": 0.5, "vib_rms": 0.02, "vib_kurtosis": 0.1,
           "vib_peak_freq": 1.0, "airflow_mean": 0.2}
# Effect of each fault at strength 1, added to the post-phase windows, in healthy SDs of the feature.
# Made to be an ideal, clearly detectable case. F1 and F2 each shift two sensor groups so that their mean |z|
# (the H1 score) is about 1.5 to 3 times that of the healthy and pre-injection trials. The blower imbalance
# shifts vibration only, with a vibration H1 score above 4 in every post trial. delta_t_mean follows from
# inlet and outlet.
THERMAL = {"inlet_temp_mean": 0.85, "outlet_temp_mean": -1.7, "coil_temp_mean": -1.7, "inlet_temp_std": 1.7,
           "outlet_temp_std": 1.7, "coil_temp_std": 1.7, "delta_t_std": 1.7}
CURRENT = {"current_mean": -1.7, "current_std": 1.7, "current_slope": 1.7}
# Imbalance raises the RMS; kurtosis and peak frequency are left as recorded. The score averages all three,
# so the RMS shift is large.
VIBRATION = {"vib_rms": 14}
AIRFLOW = {"airflow_mean": -1.6, "airflow_std": 1.6}
FAULT_EFFECTS = {
    "blocked_return_air": {**THERMAL, **CURRENT},
    "reduced_fan_speed": {**AIRFLOW, **CURRENT},
    "blower_imbalance": VIBRATION,
}
# Offsets of the injected units, as a share of a healthy unit's, so that pre-injection looks healthy.
INJECTED_UNIT, INJECTED_VISIT = 0.35, 0.2


def load_reference(path):
    """(trials x 6 windows x 20 features) of the settled INJ-1 pre-injection trials, all visits.

    Each visit is moved to the average of the visit means, so differences between visits do not
    count as trial noise (build() adds its own visit offsets).
    """
    t = pd.read_csv(path)
    t = t[(t.unit_id == "INJ-1") & (t.phase == "pre")].sort_values(["visit_id", "timestamp", "window_index"])
    visits = []
    for _, v in t.groupby("visit_id"):
        trials = v.trial_id.unique()[SKIP_FIRST:]  # in time order
        if len(trials) >= 2:
            visits.append(np.stack([v[v.trial_id == i][FEATURE_COLUMNS].to_numpy(float) for i in trials]))
    if not visits:
        raise SystemExit(f"{path}: not enough INJ-1 pre-injection reference trials")
    centre = np.mean([v.mean(axis=(0, 1)) for v in visits], axis=0)
    return np.concatenate([v - v.mean(axis=(0, 1)) + centre for v in visits])


def offsets(rng, scale):
    return np.array([rng.normal(0, UNIT_SD.get(c, 0) * scale) for c in FEATURE_COLUMNS])


def make_trial(rng, mean, residuals, shift, effect=0):
    """Six windows: baseline + shift + the residuals of one random reference trial + the fault effect."""
    x = pd.DataFrame(mean + shift + residuals[rng.integers(len(residuals))] + effect, columns=FEATURE_COLUMNS)
    x["delta_t_mean"] = x["inlet_temp_mean"] - x["outlet_temp_mean"]
    for c in FEATURE_COLUMNS:
        if c.endswith("_std") or c in ("airflow_mean", "current_mean", "vib_rms", "vib_peak_freq"):
            x[c] = x[c].clip(lower=0)
    x["ambient_rh_mean"] = x["ambient_rh_mean"].clip(0, 100)
    x["vib_kurtosis"] = x["vib_kurtosis"].clip(lower=-2)  # the lowest a kurtosis can be
    x["vib_peak_freq"] = x["vib_peak_freq"].round(1)
    return x


def visit_rows(rng, mean, residuals, shift, info, start, first_trial=0, effect=0):
    rows = []
    for k in range(TRIALS):
        when = (start + timedelta(seconds=70 * (first_trial + k))).astimezone(timezone.utc)
        x = make_trial(rng, mean, residuals, shift, effect)
        x = x.assign(**info, window_index=range(6), timestamp=when.isoformat(),
                     trial_id=f"{info['unit_id']}/syn_{when:%Y%m%d_%H%M%S}")
        if info["unit_type"] == "injected":
            x["pair_id"] = k + 1
        rows.append(x)
    return rows


def build(reference, strength=1.0, visits=2, seed=1):
    rng = np.random.default_rng(seed)
    mean = reference.mean(axis=(0, 1))
    residuals = reference - mean
    common = {"setpoint_meta": 20, "room_air_speed": "", "room_air_speed_method": "", "pair_id": ""}

    healthy = []
    unit_shift = [offsets(rng, 1.0) for _ in range(HEALTHY_UNITS)]
    for v in range(visits):
        order = range(HEALTHY_UNITS) if v % 2 == 0 else range(HEALTHY_UNITS - 1, -1, -1)
        for slot, u in enumerate(order):
            info = {**common, "unit_id": f"SYN-H{u + 1:02d}", "unit_type": "healthy", "visit_id": v + 1,
                    "phase": "normal", "fault_type": "none",
                    "location": "SBM-AVR" if u < HEALTHY_UNITS // 2 else "College of Engineering"}
            start = datetime(2027, 1, 4 + v, 7, 0, tzinfo=MANILA) + timedelta(minutes=35 * slot)
            healthy += visit_rows(rng, mean, residuals, unit_shift[u] + offsets(rng, 0.5), info, start)

    sd = pd.concat(healthy)[FEATURE_COLUMNS].std(ddof=1).to_numpy()
    injected = []
    for u in range(INJECTED_UNITS):
        unit = offsets(rng, INJECTED_UNIT)
        for f, fault in enumerate(FAULTS):
            visit = unit + offsets(rng, INJECTED_VISIT)
            effect = sd * [FAULT_EFFECTS[fault].get(c, 0) * strength for c in FEATURE_COLUMNS]
            start = datetime(2026, 12, 22 + u, 9 + 2 * f, 0, tzinfo=MANILA)
            for p, phase in enumerate(PHASES):
                info = {**common, "unit_id": f"INJ-SYN{u + 1}", "unit_type": "injected", "visit_id": f + 1,
                        "phase": phase, "fault_type": fault, "location": "residential"}
                injected += visit_rows(rng, mean, residuals, visit, info, start, first_trial=p * (TRIALS + 5),
                                       effect=effect if phase == "post" else 0)

    return {kind: pd.concat(rows, ignore_index=True)[META_COLUMNS + FEATURE_COLUMNS]
            for kind, rows in (("healthy", healthy), ("injected", injected))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reference", default=str(REPO / "experiment" / "features" / "injected_windows.csv"))
    ap.add_argument("--out", default=str(REPO / "experiment" / "features" / "synthetic"))
    ap.add_argument("--strength", type=float, default=1.0, help="scales the assumed fault effects")
    ap.add_argument("--visits", type=int, default=2, help="healthy rounds")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    reference = load_reference(args.reference)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for kind, table in build(reference, args.strength, args.visits, args.seed).items():
        table.to_csv(out / f"{kind}_windows.csv", index=False)
        print(f"{kind}: {len(table)} windows, {table.trial_id.nunique()} trials, {table.unit_id.nunique()} units")
    settings = {"SYNTHETIC": True, **vars(args), "reference_trials": len(reference),
                "unit_sd": UNIT_SD, "fault_effects_in_healthy_sd": FAULT_EFFECTS}
    (out / "synthetic_settings.json").write_text(json.dumps(settings, indent=2))
    print(f"Saved in {out}")


if __name__ == "__main__":
    main()
