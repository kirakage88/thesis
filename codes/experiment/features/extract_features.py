"""Feature extraction. Plan: documents/plans/2026-12-20_feature_extraction.md

    python extract_features.py                  every unit, rebuilds all outputs
    python extract_features.py --unit S107-1    one unit; outputs get the suffix _S107-1
    python extract_features.py --data <folder> --out <folder>

Raw trial files are only read. calibration.json (next to this script) holds the constants.
"""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]

WINDOWS = 6
WINDOW_S = 10
RATE = {"ambient": 10, "current": 10, "airflow": 10, "vibration": 100}
FAULTS = ("blocked_return_air", "reduced_fan_speed", "loose_front_panel")
PHASES = ("pre", "post", "recovery")
INVALID = "INVALID"

META_COLUMNS = ["unit_id", "unit_type", "visit_id", "trial_id", "window_index", "phase", "fault_type", "pair_id",
                "timestamp", "location", "setpoint_meta", "room_air_speed", "room_air_speed_method"]
FEATURE_COLUMNS = [
    "ambient_temp_mean", "ambient_temp_std", "ambient_rh_mean", "ambient_rh_std",
    "inlet_temp_mean", "inlet_temp_std", "outlet_temp_mean", "outlet_temp_std",
    "coil_temp_mean", "coil_temp_std", "delta_t_mean", "delta_t_std",
    "current_mean", "current_std", "current_slope",
    "vib_rms", "vib_kurtosis", "vib_peak_freq",
    "airflow_mean", "airflow_std",
]


class Skip(Exception):
    """This trial is left out; the message is the reason."""


def load_config(path):
    cfg = json.loads(Path(path).read_text())
    roles = cfg.get("probe_roles", {})
    letters = [roles.get(k) for k in ("inlet", "outlet", "coil")]
    if sorted(map(str, letters)) != ["A", "B", "C"]:
        raise SystemExit("calibration.json: probe_roles must give inlet, outlet and coil three different letters (A, B, C).")
    return cfg


def labels(meta):
    """Check and fill the labels of one trial. Returns the metadata columns (without window_index)."""
    def text(key):
        return str(meta.get(key) or "").strip()

    unit_id = text("unit_id")
    if not unit_id:
        raise Skip("unit_id is blank")
    unit_type = "injected" if unit_id.upper().startswith("INJ-") else "healthy"
    typed = text("unit_type").lower()
    if typed in ("healthy", "injected") and typed != unit_type:
        raise Skip(f"unit_type '{typed}' was typed but the unit ID means {unit_type} (injected IDs start with INJ-)")
    phase, fault = text("phase").lower(), text("fault_type").lower()
    if unit_type == "healthy":
        phase, fault = phase or "normal", fault or "none"
        if phase != "normal" or fault != "none":
            raise Skip(f"healthy unit with phase '{phase}' and fault_type '{fault}' (expected normal and none, or blank)")
    else:
        if phase not in PHASES:
            raise Skip(f"injected unit: phase '{phase}' is not one of {', '.join(PHASES)}")
        if fault not in FAULTS:
            raise Skip(f"injected unit: fault_type '{fault}' is not one of {', '.join(FAULTS)}")
    return {"unit_id": unit_id, "unit_type": unit_type, "visit_id": text("visit_id"), "phase": phase,
            "fault_type": fault, "pair_id": text("pair_id"), "timestamp": text("start_utc"),
            "location": text("location"), "setpoint_meta": text("setpoint_meta"),
            "room_air_speed": text("room_air_speed"), "room_air_speed_method": text("room_air_speed_method")}


def read_csv(folder, name, columns):
    path = folder / f"{name}.csv"
    if not path.exists():
        raise Skip(f"{name}.csv is missing")
    try:
        table = pd.read_csv(path)
        for c in columns:
            table[c] = pd.to_numeric(table[c])
    except (ValueError, KeyError, pd.errors.EmptyDataError) as e:
        raise Skip(f"{name}.csv cannot be read ({e})")
    return table


def read_fixed_rate(folder, name, columns):
    """A sensor file that must hold every sample of the 60-s trial exactly once, in order."""
    table = read_csv(folder, name, ["sample", *columns]).sort_values("sample")
    want = RATE[name] * WINDOW_S * WINDOWS
    if len(table) != want or not np.array_equal(table["sample"].to_numpy(), np.arange(want)):
        raise Skip(f"{name}.csv does not hold samples 0 to {want - 1} exactly once ({len(table)} rows)")
    return table


def linear(values, cfg, key):
    a, b = cfg["linear_fits"][key]
    return a + b * np.asarray(values, dtype=float)


def mean_std(values, what):
    good = values[~np.isnan(values)]
    if len(good) < 2:
        raise Skip(f"fewer than 2 valid readings of {what} in a window")
    return float(good.mean()), float(good.std(ddof=1))


def slope(values, rate):
    """Least-squares slope against time, per second, ignoring invalid readings."""
    t = np.arange(len(values)) / rate
    good = ~np.isnan(values)
    return float(np.polyfit(t[good], values[good], 1)[0])


def spectrum(xyz, rate, length):
    """Amplitude of the three axes combined, at k * rate / length Hz for k = 1 .. length / 2 (0 Hz left out).
    For display only: the features below take their peak frequency from their own FFT."""
    xyz = xyz - xyz.mean(axis=0)
    power = (np.abs(np.fft.rfft(xyz, n=length, axis=0)) ** 2).sum(axis=1)
    return 2 * np.sqrt(power[1:]) / len(xyz)


def vibration_features(xyz, rate):
    """xyz: (samples, 3) in m/s^2. Returns (rms, excess kurtosis, peak frequency in Hz)."""
    if np.isnan(xyz).any():
        raise Skip("invalid vibration readings")
    xyz = xyz - xyz.mean(axis=0)
    variance = (xyz ** 2).mean(axis=0)
    axis = int(np.argmax(variance))
    if variance[axis] == 0:
        raise Skip("vibration does not change within a window (sensor frozen?)")
    rms = float(np.sqrt(variance.sum()))
    kurtosis = float((xyz[:, axis] ** 4).mean() / variance[axis] ** 2 - 3)
    power = (np.abs(np.fft.rfft(xyz, axis=0)) ** 2).sum(axis=1)
    peak = int(np.argmax(power[1:])) + 1  # 0 Hz excluded
    return rms, kurtosis, peak * rate / len(xyz)


def trial_rows(folder, cfg):
    """Six rows (metadata + 20 features) for one trial folder, or Skip."""
    mf = folder / "metadata.json"
    if not mf.exists():
        raise Skip("metadata.json is missing")
    try:
        meta = json.loads(mf.read_text())
    except ValueError:
        raise Skip("metadata.json cannot be read")
    if meta.get("invalid"):
        raise Skip("marked invalid")
    if meta.get("complete") is not True:
        raise Skip("not complete")
    if meta.get("fake_data"):
        raise Skip("fake test data")
    info = labels(meta)
    info["trial_id"] = f"{info['unit_id']}/{folder.name}"

    ambient = read_fixed_rate(folder, "ambient", ["temperature", "rh"])
    current = read_fixed_rate(folder, "current", ["current_rms"])
    airflow = read_fixed_rate(folder, "airflow", ["airflow"])
    vib = read_fixed_rate(folder, "vibration", ["ax", "ay", "az"])
    probes = read_csv(folder, "probes", ["t_ms", "probe_A", "probe_B", "probe_C"])

    temp = linear(ambient["temperature"], cfg, "temperature")
    rh = linear(ambient["rh"], cfg, "rh")
    amps = linear(current["current_rms"], cfg, "current")
    air = linear(airflow["airflow"], cfg, "airflow")
    v = cfg["vibration"]
    xyz = np.column_stack([vib[a].to_numpy(float) / v["counts_per_g"] * v["g"] - v["offsets_ms2"][a]
                           for a in ("ax", "ay", "az")])
    by_role = {role: linear(probes[f"probe_{letter}"], cfg, f"probe_{letter}")
               for role, letter in cfg["probe_roles"].items()}
    delta_t = by_role["inlet"] - by_role["outlet"]
    t_ms = probes["t_ms"].to_numpy()

    rows = []
    for w in range(WINDOWS):
        slow = slice(w * 10 * WINDOW_S, (w + 1) * 10 * WINDOW_S)
        fast = slice(w * 100 * WINDOW_S, (w + 1) * 100 * WINDOW_S)
        probe = (t_ms >= w * WINDOW_S * 1000) & (t_ms < (w + 1) * WINDOW_S * 1000)
        features = [
            *mean_std(temp[slow], "ambient temperature"),
            *mean_std(rh[slow], "RH"),
            *mean_std(by_role["inlet"][probe], "inlet temperature"),
            *mean_std(by_role["outlet"][probe], "outlet temperature"),
            *mean_std(by_role["coil"][probe], "coil temperature"),
            *mean_std(delta_t[probe], "delta T"),
            *mean_std(amps[slow], "current"),
            slope(amps[slow], 10),
            *vibration_features(xyz[fast], 100),
            *mean_std(air[slow], "airflow"),
        ]
        rows.append({**info, "window_index": w, **dict(zip(FEATURE_COLUMNS, features))})
    return rows


def find_trials(data):
    """data/<unit>/trial_*/ and, to report them, data/trial_*/ saved without a unit. INVALID folders are left out."""
    units = [p for p in data.glob("*/trial_*") if p.is_dir() and p.parent.name != INVALID]
    loose = [p for p in data.glob("trial_*") if p.is_dir()]
    return sorted(units + loose, key=lambda p: (p.parent.name, p.name))


def natural(text):
    """Sort key that reads digit runs as numbers: visit 2 before 10, unit S2-1 before S10-1."""
    return [(0, int(p), "") if p.isdigit() else (1, 0, p.lower()) for p in re.findall(r"\d+|\D+", str(text))]


def window_order(row):
    """Order of the output rows: unit, visit, phase (pre, post, recovery), then trial time and window."""
    phase = PHASES.index(row["phase"]) if row["phase"] in PHASES else 0  # healthy rows are all "normal"
    return natural(row["unit_id"]), natural(row["visit_id"]), phase, row["trial_id"], row["window_index"]


def extract(data, out, cfg, unit=None):
    """Read every trial under `data` and rebuild the outputs in `out`. Returns (rows by unit type, skipped, trials used)."""
    data, out = Path(data), Path(out)
    if not data.is_dir():
        raise SystemExit(f"Data folder not found: {data}")
    rows, skipped, used = {"healthy": [], "injected": []}, [], 0
    for folder in find_trials(data):
        unit_dir = "" if folder.parent == data else folder.parent.name
        if unit and unit_dir.lower() != unit.lower():
            continue
        try:
            new = trial_rows(folder, cfg)
        except Skip as e:
            skipped.append({"unit_id": unit_dir, "trial": folder.name, "reason": str(e)})
            continue
        rows[new[0]["unit_type"]] += new
        used += 1

    out.mkdir(parents=True, exist_ok=True)
    suffix = f"_{unit}" if unit else ""
    for kind, kind_rows in rows.items():
        table = pd.DataFrame(sorted(kind_rows, key=window_order), columns=META_COLUMNS + FEATURE_COLUMNS)
        table.to_csv(out / f"{kind}_windows{suffix}.csv", index=False)
    pd.DataFrame(skipped, columns=["unit_id", "trial", "reason"]).to_csv(out / f"skipped{suffix}.csv", index=False)
    used_constants = {"run_at": datetime.now().isoformat(timespec="seconds"), "data_folder": str(data), **cfg}
    (out / f"constants_used{suffix}.json").write_text(json.dumps(used_constants, indent=2))
    return rows, skipped, used


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default=str(REPO / "experiment" / "data"))
    ap.add_argument("--out", default=str(REPO / "experiment" / "features"))
    ap.add_argument("--unit", help="only this unit's folder")
    ap.add_argument("--config", default=str(HERE / "calibration.json"))
    args = ap.parse_args()

    rows, skipped, used = extract(args.data, args.out, load_config(args.config), args.unit)
    print(f"Trials used: {used}, skipped: {len(skipped)}")
    for kind, kind_rows in rows.items():
        print(f"  {kind}: {len(kind_rows)} windows from {len({r['unit_id'] for r in kind_rows})} unit(s)")
    for s in skipped:
        print(f"  SKIPPED {s['unit_id'] or '(no unit)'}/{s['trial']}: {s['reason']}")
    print(f"Saved in {args.out}")


if __name__ == "__main__":
    main()
