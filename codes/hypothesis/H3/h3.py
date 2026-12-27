"""H3: does one PMV feature in place of the four ambient features improve detection?

    python h3.py --set synthetic --air-speed constant     (or --set real)
    python h3.py --set real --air-speed column            use the measured room_air_speed
    python h3.py --set synthetic --air-speed constant --yes    no questions

Needs h2.py, H2-short.py and h2.py --from F1 first: H3 uses the best of the eight candidates.

Step 1: one PMV value per window.
Step 2: the winning model with 17 features (PMV version): line, false positive rate, final model, scores.
Step 3: sensitivity (clothing 0.5 and 1.0 clo; constant 0.1 m/s if the speed was measured).
Step 4: AUC difference and verdict, in R (h3_tests.R).

The raw version is the saved H2 scores. Nothing in the H2 folders is changed.
Plan: documents/plans/2026-12-27_h3_h4_scripts.md
"""
import argparse
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "H2"))

import h2  # noqa: E402  (also puts H1 on the path)
import tuning  # noqa: E402
from h1 import ALL_FEATURES, FEATURES, REPO, RSCRIPT, go_on, saved  # noqa: E402
from models import MODELS  # noqa: E402
from models.common import fit_inputs, trial_median  # noqa: E402

import pmv  # noqa: E402

KEPT = [f for f in ALL_FEATURES if f not in FEATURES["ambient"]]
PMV_FEATURES = ["pmv"] + KEPT  # 1 + 16 = 17
MEASURED = {"thermal", "vane"}


# ---- room air speed -----------------------------------------------------------
def air_speed(table, how, name):
    """Room air speed of every window."""
    if how == "constant":
        return np.full(len(table), pmv.CONSTANT_SPEED)
    speed = pd.to_numeric(table["room_air_speed"], errors="coerce").to_numpy(float)
    bad = ~(np.isfinite(speed) & (speed > 0))
    if bad.any():
        raise SystemExit(f"STOP: {name}: room_air_speed is blank or not above 0 in "
                         f"{table.trial_id[bad].nunique()} trials, for example {table.trial_id[bad].iloc[0]}. "
                         "Fill it in, or use --air-speed constant for the whole study.")
    return speed


def check_methods(tables, how):
    """One method for the whole study. Returns the notes for the report."""
    methods = set()
    for t in tables:
        methods |= set(t["room_air_speed_method"].fillna("").astype(str).str.strip())
    if how == "constant":
        if methods & MEASURED:
            return [f"the data hold measured air speeds ({sorted(methods & MEASURED)}), "
                    "but the constant 0.1 m/s was used"]
        return []
    if "constant" in methods:
        raise SystemExit("STOP: some trials are marked 'constant' and --air-speed column was asked. "
                         "One method must be used for the whole study.")
    if len(methods & MEASURED) > 1:
        raise SystemExit(f"STOP: two measuring methods in the data: {sorted(methods & MEASURED)}.")
    if not methods <= MEASURED:
        return [f"room_air_speed_method is blank or unknown in some trials: {sorted(methods - MEASURED)}"]
    return []


# ---- data ---------------------------------------------------------------------
class PmvData(h2.Data):
    """h2.Data with the four ambient columns replaced by one PMV column."""

    def __init__(self, raw, how, clo=pmv.CLO):
        self.__dict__.update(raw.__dict__)
        self.speed, self.values = {}, {}
        matrices = []
        for name in ("healthy", "injected"):
            t = getattr(raw, name)
            speed = air_speed(t, how, f"{name}_windows.csv")
            value = pmv.pmv(t.ambient_temp_mean, t.ambient_rh_mean, speed, clo=clo)
            if not np.isfinite(value).all():
                raise SystemExit(f"STOP: PMV could not be computed for some {name} windows.")
            self.speed[name], self.values[name] = speed, value
            matrices.append(np.column_stack([value, t[KEPT].to_numpy(float)]))
        self.X_healthy, self.X_injected = matrices

    def fingerprint(self):
        import hashlib
        h = hashlib.sha256(super().fingerprint().encode())
        for X in (self.X_healthy, self.X_injected):
            h.update(np.round(X, 10).tobytes())
        return h.hexdigest()


class PmvRun(h2.Run):
    """The winning model on the 17 features. A tuned winner keeps the settings it was given in H2."""
    variant, script = "pmv", "h3.py"

    def __init__(self, data, work, settings=None, rerun=False, which="synthetic"):
        # not calling h2.Run.__init__: it would create folders inside H2
        self._data, self.work, self.settings = data, work, settings
        self.rerun, self.which, self.only, self.ask = rerun, which, None, False
        work.mkdir(parents=True, exist_ok=True)

    def fit_model(self, name, X, left_out, k, log=None):
        if self.settings is None:
            return MODELS[name].fit(X, log=log)
        return tuning.fit_with(name, X, self.settings, log)

    def tag(self, name):
        return "h3" + repr(self.settings)


def saved_settings(source, name):
    """The choice H2-short.py saved for this model (read only)."""
    path = source.work / f"C_{name}_tuning.csv"
    if not path.exists():
        raise SystemExit(f"STOP: {path} is missing. Run H2-short.py first.")
    table = pd.read_csv(path)
    chosen = table[(table.signature == source._signature(name)) & (table.fit == "all") & table.chosen]
    if chosen.empty:
        raise SystemExit("STOP: the saved tuning choice is out of date. Run H2-short.py again.")
    return tuning.GRID[name][int(chosen.combination.iloc[0])]


# ---- steps ----------------------------------------------------------------------
def step_pmv(job):
    d = job["data"]
    rows, summary = [], []
    for name in ("healthy", "injected"):
        t = getattr(d, name)
        speed, value = d.speed[name], d.values[name]
        outside = pmv.outside_limits(t.ambient_temp_mean, t.ambient_rh_mean, speed, value)
        one = t[h2.META + ["window_index", "ambient_temp_mean", "ambient_rh_mean"]].copy()
        one["room_air_speed_used"], one["pmv"], one["outside_limits"] = speed, value, outside
        rows.append(one)
        summary.append({"data": name, "windows": len(t), "pmv_min": value.min(), "pmv_median": np.median(value),
                        "pmv_max": value.max(), "speed_min": speed.min(), "speed_max": speed.max(),
                        "share_outside_limits": outside.mean()})
    pd.concat(rows, ignore_index=True).to_csv(job["work"] / "H3_pmv_windows.csv", index=False)
    pd.DataFrame(summary).to_csv(job["work"] / "H3_pmv_summary.csv", index=False)

    everything = pd.concat([d.healthy, d.injected], ignore_index=True)
    everything["speed_used"] = np.concatenate([d.speed["healthy"], d.speed["injected"]])
    everything["method"] = (job["how"] if job["how"] == "constant"
                            else everything.room_air_speed_method.fillna("").astype(str))
    (everything.groupby(["unit_id", "visit_id", "phase", "fault_type", "method"], dropna=False)
     .speed_used.agg(["min", "max"]).reset_index().to_csv(job["work"] / "H3_air_speed.csv", index=False))
    print(pd.DataFrame(summary).to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    saved(job["work"] / "H3_pmv_windows.csv", "PMV of every window")


def step_models(job):
    run, name = job["run"], job["name"]
    if not run.rerun and h2.is_done(run, "H3", name, None):
        print(f"  [{name}] already done for this data and these settings (use --rerun to repeat)")
        return
    h2.score_model(run, name, prefix="H3")


def final_scores(run, name):
    """Fit on all healthy units and score the injected trials (no left-out turns)."""
    d = run.data
    inputs = fit_inputs(d.X_healthy)
    model = run.fit_model(name, inputs(d.X_healthy), [], None)
    return trial_median(MODELS[name].score(model, inputs(d.X_injected)))


def versions(job):
    """label -> (air speed method, clothing) of each sensitivity check."""
    out = {"clo05": (job["how"], 0.5), "clo10": (job["how"], 1.0)}
    if job["how"] == "column":
        out["const01"] = ("constant", pmv.CLO)
    return out


def step_sensitivity(job):
    main, name = job["data"], job["name"]
    scores = main.trials_injected.copy()
    summary = []
    for label, (how, clo) in versions(job).items():
        d = PmvData(job["raw"], how, clo)
        run = PmvRun(d, job["work"], job["run"].settings, which=job["run"].which)
        print(f"  [{label}] air speed {how}, clothing {clo} clo", flush=True)
        scores[label] = final_scores(run, name)
        change = np.concatenate([d.values[k] - main.values[k] for k in ("healthy", "injected")])
        summary.append({"version": label, "air_speed": how, "clo": clo, "mean_pmv_change": change.mean(),
                        "largest_pmv_change": change[np.abs(change).argmax()]})
    scores.to_csv(job["work"] / "H3_sensitivity_scores.csv", index=False)
    pd.DataFrame(summary).to_csv(job["work"] / "H3_sensitivity_pmv.csv", index=False)
    saved(job["work"] / "H3_sensitivity_scores.csv", "trial scores of the sensitivity checks")


def step_test(job):
    name, work, source = job["name"], job["work"], job["source"]
    if not h2.is_done(job["run"], "H3", name, None):
        raise SystemExit("STOP: the PMV version has no up-to-date scores.")
    sens = work / "H3_sensitivity_scores.csv"
    if not sens.exists():
        raise SystemExit("STOP: the sensitivity scores are missing.")

    scores = job["data"].trials_injected.copy()
    for column, path in (("raw", source.work / f"C_{name}_injected_scores.csv"),
                         ("pmv", work / f"H3_{name}_injected_scores.csv")):
        scores[column] = pd.read_csv(path).set_index("trial_id").score.reindex(scores.trial_id).to_numpy()
    extra = pd.read_csv(sens).set_index("trial_id")
    for label in versions(job):
        scores[label] = extra[label].reindex(scores.trial_id).to_numpy()
    scores.to_csv(work / "H3_scores.csv", index=False)

    rates = pd.concat([pd.read_csv(source.work / f"C_{name}_rates.csv").assign(version="raw"),
                       pd.read_csv(work / f"H3_{name}_rates.csv").assign(version="pmv")])
    rates[["version", "tpr95", "fpr95", "tpr85", "fpr85", "pre_share95"]].to_csv(work / "H3_rates.csv", index=False)

    method = ("constant 0.1 m/s" if job["how"] == "constant" else "measured (room_air_speed column)")
    info = [f"model: {job['label']}" + (f", tuned settings {job['run'].settings}" if job["run"].settings else ""),
            f"air speed: {method}",
            f"PMV: ISO 7730, pythermalcomfort {version('pythermalcomfort')}; {pmv.MET} met, {pmv.CLO} clo, "
            "radiant = air temperature, work 0"] + [f"WARNING: {w}" for w in job["notes"]]
    (work / "H3_info.txt").write_text("\n".join(info) + "\n", encoding="utf-8")

    if not RSCRIPT.exists():
        raise SystemExit(f"STOP: R was not found at {RSCRIPT}")
    command = [str(RSCRIPT), str(HERE / "h3_tests.R"), job["run"].which, str(work), str(job["results"])]
    if subprocess.run(command).returncode != 0:
        raise SystemExit("STOP: the R script failed (message above).")


STEPS = [("PMV of every window", step_pmv), ("the PMV version of the winning model", step_models),
         ("sensitivity", step_sensitivity), ("AUC difference and verdict (R)", step_test)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", choices=["real", "synthetic"], dest="which", required=True)
    ap.add_argument("--air-speed", choices=["column", "constant"], required=True, dest="how",
                    help="one method for the whole study")
    ap.add_argument("--rerun", action="store_true", help="fit the PMV version again")
    ap.add_argument("--yes", action="store_true", help="do not ask between steps")
    ap.add_argument("--features", help="other folder with the two window files (for tests)")
    ap.add_argument("--h2-results", help="other H2 results folder (for tests)")
    ap.add_argument("--results", help="other H3 results folder (for tests)")
    args = ap.parse_args(argv)
    sub = "synthetic" if args.which == "synthetic" else ""
    features = Path(args.features) if args.features else REPO / "experiment" / "features" / sub
    h2_results = Path(args.h2_results) if args.h2_results else REPO / "results" / sub / "H2"
    results = Path(args.results) if args.results else REPO / "results" / sub / "H3"

    raw = h2.Data(features)
    h2.check(raw)
    data = PmvData(raw, args.how)  # stops here if the air speed is not usable
    notes = check_methods((raw.healthy, raw.injected), args.how)

    label, name, source = h2.winner(h2.Run(features, h2_results / "original", which=args.which))
    settings = saved_settings(source, name) if source.variant == "short" else None
    print(f"best candidate: {label}")
    for note in notes:
        print("  WARNING:", note)

    work = features / "H3"
    results.mkdir(parents=True, exist_ok=True)
    run = PmvRun(data, work, settings, rerun=args.rerun, which=args.which)
    job = {"raw": raw, "data": data, "run": run, "name": name, "label": label, "source": source,
           "work": work, "results": results, "how": args.how, "notes": notes}
    for i, (title, step) in enumerate(STEPS, 1):
        print(f"\nStep {i}: {title}", flush=True)
        step(job)
        if i < len(STEPS) and not args.yes and not go_on(f"Continue to step {i + 1}? [Y/n] "):
            print("Stopped. Run the same command again; finished models are kept.")
            return
    print("\nDone.")


if __name__ == "__main__":
    main()
