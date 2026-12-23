"""H1a and H1b, one step at a time. After each step it lists the saved files and asks to continue.

    python h1.py                      asks which data set
    python h1.py --set synthetic      (or --set real)
    python h1.py --set real --from 3  start again at step 3
    python h1.py --set synthetic --yes   no questions

Step 1: z = |value - healthy mean| / healthy SD, for every feature in every window.
Step 2: one score per trial (average z of a feature set, then the median of the six windows).
Step 3: pair pre and post (same unit, fault, pair_id). H1a pools the units; H1b keeps them apart.
Step 4: the tests, in R (h1_tests.R).
"""
import argparse
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
FEATURES = {
    "ambient": ["ambient_temp_mean", "ambient_temp_std", "ambient_rh_mean", "ambient_rh_std"],
    "thermal": [f"{p}_{s}" for p in ("inlet_temp", "outlet_temp", "coil_temp", "delta_t") for s in ("mean", "std")],
    "current": ["current_mean", "current_std", "current_slope"],
    "vibration": ["vib_rms", "vib_kurtosis", "vib_peak_freq"],
    "airflow": ["airflow_mean", "airflow_std"],
}
ALL_FEATURES = [f for group in FEATURES.values() for f in group]
GROUPS = list(FEATURES)
# H1b: without and with vibration (airflow is in neither)
SETS = {**FEATURES,
        "base": FEATURES["ambient"] + FEATURES["thermal"] + FEATURES["current"],
        "vib": FEATURES["ambient"] + FEATURES["thermal"] + FEATURES["current"] + FEATURES["vibration"]}
ID_COLUMNS = ["unit_id", "unit_type", "visit_id", "trial_id", "phase", "fault_type", "pair_id"]


RSCRIPT = Path(r"C:\Program Files\R\R-4.6.2\bin\Rscript.exe")


def read_windows(path, unit_type):
    if not path.exists():
        raise SystemExit(f"STOP: {path} does not exist.")
    t = pd.read_csv(path)
    missing = [c for c in ID_COLUMNS + ["window_index"] + ALL_FEATURES if c not in t.columns]
    if missing:
        raise SystemExit(f"STOP: {path.name} lacks the columns {missing}")
    if t.empty:
        raise SystemExit(f"STOP: {path.name} has no windows. No {unit_type} trials have been recorded or extracted yet.")
    if not (t.unit_type == unit_type).all():
        raise SystemExit(f"STOP: {path.name} holds rows that are not {unit_type}.")
    if not np.isfinite(t[ALL_FEATURES].to_numpy(float)).all():
        raise SystemExit(f"STOP: {path.name} has empty or infinite feature values.")
    windows = t.groupby("trial_id").window_index.apply(lambda w: sorted(w) == list(range(6)))
    if not windows.all():
        raise SystemExit(f"STOP: trials without windows 0 to 5 exactly once: {list(windows[~windows].index)[:5]}")
    return t


def need(path, step):
    if not path.exists():
        raise SystemExit(f"STOP: {path.name} is missing. Run {step} first.")
    return pd.read_csv(path)


def zscores(healthy, injected):
    """(mean and SD per feature, |z| of every healthy and injected window)."""
    if healthy.unit_id.nunique() < 2:
        raise SystemExit("STOP: at least 2 healthy units are needed.")
    both = set(healthy.unit_id) & set(injected.unit_id)
    if both:
        raise SystemExit(f"STOP: units in both files: {sorted(both)}")
    mean, sd = healthy[ALL_FEATURES].mean(), healthy[ALL_FEATURES].std(ddof=1)
    flat = list(sd[~(sd > 1e-12)].index)
    if flat:
        raise SystemExit(f"STOP: these features never change in the healthy data, so z cannot be computed: {flat}")
    windows = pd.concat([healthy, injected], ignore_index=True)
    z = windows[ID_COLUMNS + ["window_index"]].copy()
    z[ALL_FEATURES] = (windows[ALL_FEATURES] - mean).abs() / sd
    stats = pd.DataFrame({"feature": ALL_FEATURES, "healthy_mean": mean.values, "healthy_sd": sd.values})
    return stats, z


def trial_scores(z):
    window = z[ID_COLUMNS + ["window_index"]].copy()
    for name, features in SETS.items():
        window[f"score_{name}"] = z[features].mean(axis=1)
    scores = [f"score_{name}" for name in SETS]
    trials = window.groupby("trial_id", sort=False)
    out = trials[ID_COLUMNS].first().reset_index(drop=True)
    out[scores] = trials[scores].median().to_numpy()
    return out


KEY = ["unit_id", "fault_type", "pair_id"]


def pair(scores):
    """One row per unit, fault and pair_id with the pre and post scores. Also returns the warnings."""
    t = scores[(scores.unit_type == "injected") & scores.phase.isin(["pre", "post"])]
    warnings = []
    blank = t.pair_id.isna()
    if blank.any():
        warnings.append(f"{blank.sum()} pre/post trial(s) without a pair_id are left out")
        t = t[~blank]
    twice = t[t.duplicated(KEY + ["phase"], keep=False)]
    if len(twice):
        raise SystemExit(f"STOP: two trials share unit, fault, phase and pair_id:\n{twice[KEY + ['phase', 'trial_id']]}")
    columns = [c for c in scores.columns if c.startswith("score_")]
    pre, post = (t[t.phase == p][KEY + columns] for p in ("pre", "post"))
    both = pre.merge(post, on=KEY, how="outer", suffixes=("_pre", "_post"), indicator=True)
    for (unit, fault), rows in both.groupby(["unit_id", "fault_type"]):
        lonely = (rows._merge != "both").sum()
        paired = len(rows) - lonely
        if lonely or paired != 20:
            warnings.append(f"{unit} {fault}: {paired} pairs (20 planned), {lonely} trial(s) without a partner")
    pairs = both[both._merge == "both"].drop(columns="_merge")
    if pairs.empty:
        raise SystemExit("STOP: no pre/post pairs found.")
    return pairs.sort_values(KEY), warnings


def h1a_table(pairs):
    """Long table, all units pooled: one row per pair and sensor group, d = post - pre."""
    parts = [pairs[KEY].assign(group=g, pre=pairs[f"score_{g}_pre"], post=pairs[f"score_{g}_post"]) for g in GROUPS]
    table = pd.concat(parts, ignore_index=True)
    table["d"] = table.post - table.pre
    return table.sort_values(["group", "fault_type", "unit_id", "pair_id"])


def h1b_table(pairs, scores):
    """Per unit: scaled scores without (base) and with (vib) vibration, and delta = d_vib - d_base."""
    healthy = scores[scores.unit_type == "healthy"]
    sigma = {v: healthy[f"score_{v}"].std(ddof=1) for v in ("base", "vib")}
    if not all(s > 0 for s in sigma.values()):
        raise SystemExit("STOP: the healthy trial scores do not vary.")
    table = pairs[KEY].copy()
    for v in ("base", "vib"):
        table[f"{v}_pre"] = pairs[f"score_{v}_pre"] / sigma[v]
        table[f"{v}_post"] = pairs[f"score_{v}_post"] / sigma[v]
        table[f"d_{v}"] = table[f"{v}_post"] - table[f"{v}_pre"]
    table["delta"] = table.d_vib - table.d_base
    return table, pd.DataFrame({"set": list(sigma), "healthy_sd": list(sigma.values()), "healthy_trials": len(healthy)})


def saved(path, note):
    rows = f" ({len(pd.read_csv(path))} rows)" if path.suffix == ".csv" else ""
    print(f"  Saved: {path}{rows} - {note}")


def step1(source, out, results):
    healthy = read_windows(source / "healthy_windows.csv", "healthy")
    injected = read_windows(source / "injected_windows.csv", "injected")
    stats, z = zscores(healthy, injected)
    stats.to_csv(out / "01_healthy_stats.csv", index=False)
    z.to_csv(out / "01_zscores.csv", index=False)
    saved(out / "01_healthy_stats.csv", "healthy mean and SD of each feature")
    saved(out / "01_zscores.csv", "z score of every feature in every window")


def step2(source, out, results):
    table = trial_scores(need(out / "01_zscores.csv", "step 1"))
    table.to_csv(out / "02_trial_scores.csv", index=False)
    saved(out / "02_trial_scores.csv", "one row per trial")


def step3(source, out, results):
    scores = need(out / "02_trial_scores.csv", "step 2")
    pairs, warnings = pair(scores)
    h1b, sigma = h1b_table(pairs, scores)
    h1a_table(pairs).to_csv(out / "03_h1a_pairs.csv", index=False)
    h1b.to_csv(out / "03_h1b_pairs.csv", index=False)
    sigma.to_csv(out / "03_h1b_sigma.csv", index=False)
    (out / "03_warnings.txt").write_text("\n".join(warnings), encoding="utf-8")
    saved(out / "03_h1a_pairs.csv", "pre/post pairs, units pooled")
    saved(out / "03_h1b_pairs.csv", "pre/post pairs per unit, without and with vibration")
    saved(out / "03_h1b_sigma.csv", "healthy SD used to scale H1b")
    for w in warnings:
        print("  WARNING:", w)


def step4(source, out, results):
    need(out / "03_h1a_pairs.csv", "step 3")
    if not RSCRIPT.exists():
        raise SystemExit(f"STOP: R was not found at {RSCRIPT}")
    which = "synthetic" if "synthetic" in results.parts else "real"
    command = [str(RSCRIPT), str(Path(__file__).with_name("h1_tests.R")), which, str(out), str(results)]
    if subprocess.run(command).returncode != 0:
        raise SystemExit("STOP: the R tests failed (message above).")


STEPS = [("z score of every feature", step1), ("trial scores", step2),
         ("pairing and pooling", step3), ("H1a and H1b tests (R)", step4)]


def go_on(question):
    try:
        return input(question).strip().lower() in ("", "y", "yes")
    except (EOFError, KeyboardInterrupt):
        print()
        return False


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", choices=["real", "synthetic"], dest="which")
    ap.add_argument("--from", type=int, default=1, choices=[1, 2, 3, 4], dest="start")
    ap.add_argument("--yes", action="store_true", help="do not ask between steps")
    ap.add_argument("--features", help="other folder with the two window files (for tests)")
    ap.add_argument("--results", help="other results folder (for tests)")
    args = ap.parse_args(argv)
    if not args.which:
        try:
            args.which = {"r": "real", "s": "synthetic"}[input("Real or synthetic data? [r/s] ").strip().lower()[:1]]
        except (KeyError, EOFError, KeyboardInterrupt):
            raise SystemExit("STOP: answer r or s.")
    sub = "synthetic" if args.which == "synthetic" else ""
    source = Path(args.features) if args.features else REPO / "experiment" / "features" / sub
    out = source / "H1"
    results = Path(args.results) if args.results else REPO / "results" / sub / "H1"
    out.mkdir(parents=True, exist_ok=True)

    for number, (name, run) in enumerate(STEPS, start=1):
        if number < args.start:
            continue
        print(f"\nStep {number} of {len(STEPS)}: {name}", flush=True)
        run(source, out, results)
        if number < len(STEPS) and not args.yes and not go_on(f"Continue to step {number + 1}? [Y/n] "):
            print(f"Stopped. To go on later: python {Path(__file__).name} --set {args.which} --from {number + 1}")
            return
    print("\nDone.")


if __name__ == "__main__":
    main()
