"""H4a (false alarms on unseen units) and the H4b confound description.

    python h4.py --set synthetic             (or --set real)

Needs h2.py, H2-short.py and h2.py --from F1 first: H4 uses the best of the eight candidates.
Nothing is fitted here; only the scores H2 saved are read. The statistics are in R (h4_tests.R).

Site names come from the location column. To override them, put sites.csv (columns unit_id, site)
next to healthy_windows.csv.

Plan: documents/plans/2026-12-27_h3_h4_scripts.md
"""
import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "H2"))

import h2  # noqa: E402  (also puts H1 on the path)
from h1 import REPO, RSCRIPT, saved  # noqa: E402

LOCAL_TIME = "Asia/Manila"


def saved_scores(source, name, kind):
    path = source.work / f"C_{name}_{kind}.csv"
    if not path.exists():
        raise SystemExit(f"STOP: {path} is missing. Run {source.script} again.")
    return pd.read_csv(path)


def trials_table(source, name):
    """One row per healthy trial: flagged as an unseen unit (nested) and by the final model."""
    nested = saved_scores(source, name, "fpr_trials")
    inside = saved_scores(source, name, "insample").set_index("trial_id").score
    tau = saved_scores(source, name, "rates").tau95.iloc[0]
    out = nested[["unit_id", "trial_id"]].copy()
    out["flag_out"] = nested.flag95.astype(bool).astype(int)
    score = inside.reindex(out.trial_id)
    if score.isna().any():
        raise SystemExit("STOP: the in-sample scores do not cover every trial. Run H2 again.")
    out["flag_in"] = (score.to_numpy() > tau).astype(int)
    return out, float(tau)


def site_of_units(windows, source_folder):
    override = source_folder / "sites.csv"
    if override.exists():
        table = pd.read_csv(override, dtype=str)
        sites = dict(zip(table.unit_id.str.strip(), table.site.str.strip()))
    else:
        if "location" not in windows.columns:
            raise SystemExit("STOP: healthy_windows.csv has no location column (needed for the site).")
        text = windows.location.fillna("").astype(str).str.strip()
        per_unit = text.groupby(windows.unit_id).unique()
        mixed = {u: list(v) for u, v in per_unit.items() if len(v) != 1 or not v[0]}
        if mixed:
            raise SystemExit(f"STOP: these units have a blank or changing location: {mixed}. "
                             "Fix them with the trial editor, or add sites.csv.")
        sites = {u: v[0] for u, v in per_unit.items()}
    missing = sorted(set(windows.unit_id) - set(sites))
    if missing:
        raise SystemExit(f"STOP: no site for {missing}")
    names = sorted({sites[u] for u in windows.unit_id.unique()})
    if len(names) != 2:
        raise SystemExit(f"STOP: there must be exactly two sites, found {names}. "
                         "Type the location the same way for every unit, or add sites.csv.")
    return sites


def visits_table(windows, scores, sites):
    """One row per visit: median trial score, mean temperature and humidity, start time, site."""
    if "timestamp" not in windows.columns:
        raise SystemExit("STOP: healthy_windows.csv has no timestamp column.")
    time = pd.to_datetime(windows.timestamp, utc=True, format="ISO8601", errors="coerce")
    if time.isna().any():
        raise SystemExit(f"STOP: blank or unreadable timestamp in {windows.trial_id[time.isna()].iloc[0]}")
    w = windows.assign(time=time)
    keys = ["unit_id", "visit_id"]
    visits = w.groupby(keys).agg(temperature=("ambient_temp_mean", "mean"), rh=("ambient_rh_mean", "mean"),
                                 start=("time", "min")).reset_index()
    score = scores.groupby(keys).score.median().rename("score").reset_index()
    visits = visits.merge(score, on=keys, how="left")
    if visits.score.isna().any():
        raise SystemExit("STOP: some visits have no score. Run H2 again.")
    local = visits.start.dt.tz_convert(LOCAL_TIME)
    visits["period"] = (local.dt.hour < 12).map({True: "morning", False: "afternoon"})
    visits["start"] = local.dt.strftime("%Y-%m-%d %H:%M")
    visits["site"] = visits.unit_id.map(sites)
    return visits


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", choices=["real", "synthetic"], dest="which", required=True)
    ap.add_argument("--features", help="other folder with the window files (for tests)")
    ap.add_argument("--h2-results", help="other H2 results folder (for tests)")
    ap.add_argument("--results", help="other H4 results folder (for tests)")
    args = ap.parse_args(argv)
    sub = "synthetic" if args.which == "synthetic" else ""
    features = Path(args.features) if args.features else REPO / "experiment" / "features" / sub
    h2_results = Path(args.h2_results) if args.h2_results else REPO / "results" / sub / "H2"
    results = Path(args.results) if args.results else REPO / "results" / sub / "H4"

    run = h2.Run(features, h2_results / "original", which=args.which)
    h2.check(run.data)
    label, name, source = h2.winner(run)
    print(f"best candidate: {label}")

    trials, tau = trials_table(source, name)
    windows = run.data.healthy
    visits = visits_table(windows, saved_scores(source, name, "healthy_scores"),
                          site_of_units(windows, features))

    work = features / "H4"
    work.mkdir(parents=True, exist_ok=True)
    results.mkdir(parents=True, exist_ok=True)
    trials.to_csv(work / "H4_trials.csv", index=False)
    visits.to_csv(work / "H4_visits.csv", index=False)
    (work / "H4_info.txt").write_text(f"model: {label}\nthreshold (tau95): {tau:.6g}\n", encoding="utf-8")
    saved(work / "H4_trials.csv", "flags of every healthy trial under both rates")
    saved(work / "H4_visits.csv", "one row per visit")

    if not RSCRIPT.exists():
        raise SystemExit(f"STOP: R was not found at {RSCRIPT}")
    command = [str(RSCRIPT), str(HERE / "h4_tests.R"), args.which, str(work), str(results)]
    if subprocess.run(command).returncode != 0:
        raise SystemExit("STOP: the R script failed (message above).")
    print("\nDone.")


if __name__ == "__main__":
    main()
