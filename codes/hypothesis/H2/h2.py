"""H2a and H2b, one step at a time. After each step it asks to continue.

    python h2.py                             asks which data set, then runs A1 to D4
    python h2.py --set synthetic             (or --set real)
    python h2.py --set synthetic --from C    start again at a step
    python h2.py --set synthetic --model iforest    step C for one model only (fixed and tuned)
    python h2.py --set synthetic --from E1   H2b (PCA), after D4
    python h2.py --set synthetic --yes       no questions

A1 check, A2 scale, B1 model check,
C  eight candidates, the four models with fixed and with tuned settings, without stopping between them.
   Per candidate: line (C1), false positive rate (C2), final model and scores (C3), true positive rate (C4),
D1 summary, D2 Wilcoxon (R), D3 AUC (R), D4 verdict (R), all eight together in combined/,
E1 PCA, E2 scoring with PCA, E3 non-inferiority (R).

H2-short.py and H2-long.py run the same steps with their own four models only.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "H1"))
from h1 import ALL_FEATURES, REPO, RSCRIPT, go_on, read_windows, saved  # noqa: E402

from models import MODELS  # noqa: E402
from models.common import fit_inputs, line, trial_median  # noqa: E402

META = ["unit_id", "unit_type", "visit_id", "trial_id", "phase", "fault_type", "pair_id"]
AMBIENT = ["ambient_temp_mean", "ambient_rh_mean"]
FAULTS = ["blocked_return_air", "reduced_fan_speed", "blower_imbalance"]


# ---- data -------------------------------------------------------------------
class Data:
    """Windows ordered by trial (six per trial) and one metadata row per trial."""

    def __init__(self, source):
        tables = []
        for name, kind in (("healthy_windows.csv", "healthy"), ("injected_windows.csv", "injected")):
            t = read_windows(source / name, kind)
            tables.append(t.sort_values(["unit_id", "trial_id", "window_index"]).reset_index(drop=True))
        self.healthy, self.injected = tables
        self.X_healthy, self.X_injected = (t[ALL_FEATURES].to_numpy(float) for t in tables)
        self.trials_healthy, self.trials_injected = (t.iloc[::6][META].reset_index(drop=True) for t in tables)
        self.unit_of_window = self.healthy.unit_id.to_numpy()
        self.unit_of_trial = self.trials_healthy.unit_id.to_numpy()
        self.units = sorted(set(self.unit_of_trial))

    def fingerprint(self):
        h = hashlib.sha256()
        for t in (self.healthy, self.injected):
            h.update(t[META + ["window_index"] + ALL_FEATURES].to_csv(index=False).encode())
        return h.hexdigest()


class Run:
    """The fixed-settings run. tuning.py subclasses it for H2-long.py and H2-short.py."""
    variant, script = "original", "h2.py"

    def __init__(self, source, results, only=None, rerun=False, ask=False, which="synthetic"):
        self.source, self.results, self.only, self.rerun, self.ask = source, results, only, rerun, ask
        self.which = which
        self.shared = source / "H2"  # A and B files, the same for every variant
        self.work = self.shared / self.variant  # C and E files
        self.work.mkdir(parents=True, exist_ok=True)
        results.mkdir(parents=True, exist_ok=True)
        self._data = None

    @property
    def data(self):
        if self._data is None:
            self._data = Data(self.source)
        return self._data

    # hooks for the tuned variants; the fixed-settings run changes nothing
    def fit_model(self, name, X, left_out, k, log=None):
        return MODELS[name].fit(X, log=log)

    def start_model(self, name, k):
        pass

    def finish_model(self, name, k):
        pass

    def tag(self, name):
        return ""


# ---- A and B ----------------------------------------------------------------
def check(d):
    """Stops on unusable data; returns the warnings."""
    both = set(d.healthy.unit_id) & set(d.injected.unit_id)
    if both:
        raise SystemExit(f"STOP: units in both files: {sorted(both)}")
    if len(d.units) < 3:
        raise SystemExit("STOP: at least 3 healthy units are needed (two are left out at once).")
    t = d.trials_injected
    twice = t[t.pair_id.notna() & t.duplicated(["unit_id", "fault_type", "phase", "pair_id"], keep=False)]
    if len(twice):
        raise SystemExit(f"STOP: two trials share unit, fault, phase and pair_id: {list(twice.trial_id)[:4]}")
    missing = [f for f in FAULTS if f not in set(t.fault_type)]
    if missing:
        raise SystemExit(f"STOP: no injected trials for {missing}")
    warnings = []
    flat = [f for f, sd in zip(ALL_FEATURES, d.X_healthy.std(axis=0)) if not sd > 1e-12]
    if flat:
        warnings.append(f"features that never change in the healthy data: {flat}")
    for unit in sorted(set(t.unit_id)):
        for fault in FAULTS:
            rows = t[(t.unit_id == unit) & (t.fault_type == fault)]
            pre, post = (set(rows[rows.phase == p].pair_id.dropna()) for p in ("pre", "post"))
            if len(pre & post) != 20 or pre ^ post:
                warnings.append(f"{unit} {fault}: {len(pre & post)} pairs (20 planned), "
                                f"{len(pre ^ post)} without a partner")
    return warnings


def step_a1(run):
    d = run.data
    warnings = check(d)
    t = d.trials_injected
    text = [f"healthy: {len(d.units)} units, {len(d.trials_healthy)} trials, {len(d.healthy)} windows",
            f"injected: {t.unit_id.nunique()} units, {len(t)} trials, {len(d.injected)} windows",
            "", "trials per injected unit, fault and phase:",
            t.groupby(["unit_id", "fault_type", "phase"]).size().to_string(), "",
            f"warnings: {len(warnings)}"] + [f"  {w}" for w in warnings]
    path = run.shared / "A1_report.txt"
    path.write_text("\n".join(text) + "\n", encoding="utf-8")
    print("\n".join(text[:2]))
    for w in warnings:
        print("  WARNING:", w)
    saved(path, "counts and warnings")


def step_a2(run):
    d = run.data
    inputs = fit_inputs(d.X_healthy)
    pd.DataFrame({"feature": ALL_FEATURES, "healthy_mean": inputs.mean, "healthy_sd": inputs.sd}).to_csv(
        run.shared / "A2_scaler.csv", index=False)
    windows = pd.concat([d.healthy, d.injected], ignore_index=True)
    out = windows[META + ["window_index"]].copy()
    out[ALL_FEATURES] = inputs(windows[ALL_FEATURES].to_numpy(float))
    out.to_csv(run.shared / "A2_scaled_windows.csv", index=False)
    saved(run.shared / "A2_scaler.csv", "mean and SD of all healthy windows")
    saved(run.shared / "A2_scaled_windows.csv", "for inspection; the left-out turns scale again by themselves")


def step_b1(run):
    d = run.data
    X = fit_inputs(d.X_healthy)(d.X_healthy)
    X = X[::max(1, len(X) // 600)]
    odd = X[:50] + 8.0
    text, failed = [], []
    for name, m in MODELS.items():
        normal = m.score(m.fit(X), X)
        again = m.score(m.fit(X), X)
        strange = m.score(m.fit(X), odd)
        ok = (np.isfinite(normal).all() and np.isfinite(strange).all()
              and np.median(strange) > np.median(normal) and np.allclose(normal, again))
        text.append(f"{name:12s} {'OK' if ok else 'FAILED'}  typical score {np.median(normal):.4g}, "
                    f"obvious outlier {np.median(strange):.4g}")
        print("  " + text[-1])
        if not ok:
            failed.append(name)
    (run.shared / "B1_model_check.txt").write_text("\n".join(text), encoding="utf-8")
    saved(run.shared / "B1_model_check.txt", "model check")
    if failed:
        raise SystemExit(f"STOP: model check failed for {failed}")


# ---- C ----------------------------------------------------------------------
def signature(d, module, k, tag=""):
    """Changes when the data, the model file, the shared code or k changes."""
    h = hashlib.sha256(d.fingerprint().encode())
    for path in (Path(module.__file__), Path(module.__file__).with_name("common.py")):
        h.update(path.read_bytes())
    settings = {n: v for n, v in vars(module).items() if n.isupper()}
    h.update(repr((sorted(settings.items()), k)).encode())
    h.update(tag.encode())
    return h.hexdigest()


def is_done(run, prefix, name, k):
    path = run.work / f"{prefix}_{name}_done.json"
    return path.exists() and json.loads(path.read_text())["signature"] == signature(run.data, MODELS[name], k, run.tag(name))


def score_model(run, name, prefix="C", k=None):
    """C1 to C4 for one model. prefix E2 and k = number of components for the PCA version."""
    d, m = run.data, MODELS[name]
    start = time.time()
    run.start_model(name, k)

    def fit_without(left_out, log=None):
        keep = ~np.isin(d.unit_of_window, left_out)
        inputs = fit_inputs(d.X_healthy[keep], k)
        return inputs, run.fit_model(name, inputs(d.X_healthy[keep]), left_out, k, log)

    def scores_of(fitted, windows):
        inputs, model = fitted
        return trial_median(m.score(model, inputs(windows)))

    def unit_scores(fitted, unit):
        return scores_of(fitted, d.X_healthy[d.unit_of_window == unit])

    print(f"\n  [{name}] C1: line from leave-one-unit-out ({len(d.units)} turns)", flush=True)
    held_out = {}
    for i, u in enumerate(d.units, 1):
        t0 = time.time()
        held_out[u] = unit_scores(fit_without([u]), u)
        print(f"    turn {i:2d}/{len(d.units)}  left out {u:10s} median score {np.median(held_out[u]):9.4f}"
              f"  {time.time() - t0:5.1f}s", flush=True)
    pooled = np.concatenate([held_out[u] for u in d.units])
    tau95, tau85 = line(pooled, 95), line(pooled, 85)
    healthy = d.trials_healthy.copy()
    for u in d.units:
        healthy.loc[d.unit_of_trial == u, "score"] = held_out[u]
    healthy.to_csv(run.work / f"{prefix}_{name}_healthy_scores.csv", index=False)
    print(f"    line: tau95 = {tau95:.4f}, tau85 = {tau85:.4f}")

    print(f"  [{name}] C2: false positive rate, nested ({len(d.units)} turns)", flush=True)
    pairs = {}  # {two units left out: {unit: its trial scores}}
    fpr_rows, flagged, seen = [], 0, 0
    for i, u in enumerate(d.units, 1):
        t0 = time.time()
        others = [v for v in d.units if v != u]
        for j, v in enumerate(others, 1):
            key = frozenset((u, v))
            if key not in pairs:
                print(f"    turn {i:2d}: fit {j:2d}/{len(others)}", end="\r", flush=True)
                fitted = fit_without([u, v])
                pairs[key] = {w: unit_scores(fitted, w) for w in (u, v)}
        rest = np.concatenate([pairs[frozenset((u, v))][v] for v in others])
        own95, own85 = line(rest, 95), line(rest, 85)
        over95, over85 = held_out[u] > own95, held_out[u] > own85
        rows = healthy[healthy.unit_id == u].copy()
        rows["tau95"], rows["tau85"], rows["flag95"], rows["flag85"] = own95, own85, over95, over85
        fpr_rows.append(rows)
        flagged, seen = flagged + int(over95.sum()), seen + len(over95)
        print(f"    turn {i:2d}/{len(d.units)}  {u:10s} line {own95:9.4f}  flagged {int(over95.sum()):3d}/"
              f"{len(over95):<3d}  running FPR {flagged / seen:6.1%}  {time.time() - t0:6.1f}s", flush=True)
    fpr = pd.concat(fpr_rows, ignore_index=True)
    fpr.to_csv(run.work / f"{prefix}_{name}_fpr_trials.csv", index=False)

    print(f"  [{name}] C3: final model on all {len(d.units)} healthy units", flush=True)
    final = fit_without([], log=lambda text: print(text, flush=True))
    injected = d.trials_injected.copy()
    injected["score"] = scores_of(final, d.X_injected)
    injected.to_csv(run.work / f"{prefix}_{name}_injected_scores.csv", index=False)
    insample = d.trials_healthy.copy()
    insample["score"] = scores_of(final, d.X_healthy)
    insample.to_csv(run.work / f"{prefix}_{name}_insample.csv", index=False)
    joblib.dump(final, run.work / f"{prefix}_{name}_model.joblib")

    post, pre = injected[injected.phase == "post"], injected[injected.phase == "pre"]
    rates = {"model": name, "tau95": tau95, "tau85": tau85,
             "healthy_trials": len(fpr), "healthy_flagged95": int(fpr.flag95.sum()),
             "fpr95": fpr.flag95.mean(), "fpr85": fpr.flag85.mean(),
             "post_trials": len(post), "post_flagged95": int((post.score > tau95).sum()),
             "tpr95": (post.score > tau95).mean(), "tpr85": (post.score > tau85).mean(),
             "pre_share95": (pre.score > tau95).mean(), "seconds": round(time.time() - start, 1)}
    pd.DataFrame([rates]).to_csv(run.work / f"{prefix}_{name}_rates.csv", index=False)
    (run.work / f"{prefix}_{name}_done.json").write_text(json.dumps({"signature": signature(d, m, k, run.tag(name))}))
    print(f"  [{name}] C4: TPR {rates['tpr95']:.1%} ({rates['post_flagged95']}/{len(post)} post trials), "
          f"FPR {rates['fpr95']:.1%} ({rates['healthy_flagged95']}/{len(fpr)}), "
          f"pre above line {rates['pre_share95']:.1%}, {rates['seconds']:.0f}s")
    run.finish_model(name, k)


def both_runs(run):
    """The fixed-settings run and the tuned one that goes with it."""
    from tuning import ShortRun  # here because tuning.py imports this file

    tuned = ShortRun(run.source, run.results.parent / ShortRun.variant, rerun=run.rerun, which=run.which)
    tuned._data = run.data
    return {"fixed": run, "tuned": tuned}


def candidates(run):
    """(label, run that holds the scores, model): eight for h2.py, four for H2-short.py and H2-long.py."""
    if run.variant != "original":
        return [(n, run, n) for n in MODELS]
    runs = both_runs(run)
    return [(f"{n}_{kind}", source, n) for n in MODELS for kind, source in runs.items()]  # fixed wins a tie


def settings_used(source, name):
    if source.variant == "original":
        return str({n.lower(): v for n, v in vars(MODELS[name]).items() if n.isupper() and n != "NAME"})
    table = source._table(name)
    counts = table[table.chosen].settings.value_counts()
    return counts.index[0] if len(counts) == 1 else f"{counts.index[0]} (most often chosen)"


def step_c(run):
    check(run.data)
    todo = [c for c in candidates(run) if not run.only or c[2] == run.only]
    for i, (label, source, name) in enumerate(todo, 1):
        print(f"\n  Candidate {i} of {len(todo)}: {label}", flush=True)
        if not source.rerun and is_done(source, "C", name, None):
            print(f"  [{name}] already done for this data and these settings (use --rerun to repeat)")
        else:
            score_model(source, name)
    print("\n  Settings used:")
    for label, source, name in todo:
        print(f"    {label:20s} {settings_used(source, name)}")


# ---- D and E ----------------------------------------------------------------
def need_scores(run, prefix, name, k=None):
    if not is_done(run, prefix, name, k):
        step = "step C" if prefix == "C" else "step E2"
        raise SystemExit(f"STOP: {name} has no up-to-date scores. Run {step} first.")


def write_summary(run, rows):
    """rows: (label, run that holds the scores, model)."""
    d = run.data
    injected, insample = d.trials_injected.copy(), d.trials_healthy.copy()
    summary, per_unit = [], []
    for label, source, name in rows:
        need_scores(source, "C", name)
        scores = pd.read_csv(source.work / f"C_{name}_injected_scores.csv")
        injected[f"score_{label}"] = scores.set_index("trial_id").score.reindex(injected.trial_id).to_numpy()
        inside = pd.read_csv(source.work / f"C_{name}_insample.csv")
        insample[f"score_{label}"] = inside.set_index("trial_id").score.reindex(insample.trial_id).to_numpy()
        rates = pd.read_csv(source.work / f"C_{name}_rates.csv").iloc[0]
        summary.append({**rates.to_dict(), "model": label})
        for unit, t in scores.groupby("unit_id"):
            post, pre = t[t.phase == "post"].score, t[t.phase == "pre"].score
            per_unit.append({"model": label, "unit_id": unit, "tpr95": (post > rates.tau95).mean(),
                             "pre_share95": (pre > rates.tau95).mean(),
                             "tpr_not_from_fault_alone": bool((pre > rates.tau95).mean() > 0.15)})
    injected.to_csv(run.work / "C_injected_scores.csv", index=False)
    insample.to_csv(run.work / "C_insample_healthy.csv", index=False)
    summary, per_unit = pd.DataFrame(summary), pd.DataFrame(per_unit)
    summary.to_csv(run.results / "h2a_summary.csv", index=False)
    per_unit.to_csv(run.results / "h2a_per_unit.csv", index=False)

    ambient = []
    for unit, t in d.injected.groupby("unit_id"):
        for f in AMBIENT:
            low, high = d.healthy[f].min(), d.healthy[f].max()
            ambient.append({"unit_id": unit, "feature": f, "unit_min": t[f].min(), "unit_max": t[f].max(),
                            "healthy_min": low, "healthy_max": high,
                            "share_outside_healthy": ((t[f] < low) | (t[f] > high)).mean()})
    pd.DataFrame(ambient).to_csv(run.results / "h2a_ambient.csv", index=False)

    show = summary[["model", "fpr95", "tpr95", "pre_share95", "fpr85", "tpr85", "seconds"]]
    print(show.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print()
    print(per_unit.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    saved(run.results / "h2a_summary.csv", "TPR and FPR per model")
    saved(run.results / "h2a_per_unit.csv", "TPR and pre share per injected unit")


def r_step(run, step):
    if not RSCRIPT.exists():
        raise SystemExit(f"STOP: R was not found at {RSCRIPT}")
    command = [str(RSCRIPT), str(HERE / "h2_tests.R"), step, run.which, str(run.work), str(run.results)]
    if subprocess.run(command).returncode != 0:
        raise SystemExit("STOP: the R script failed (message above).")


def comparison(run):
    """Where D1 to D4 write: combined/ for h2.py's eight candidates, else the run's own folders."""
    if run.variant != "original":
        return run
    fixed_and_tuned(run)  # stops unless all eight candidates are up to date
    return combined_run(run)


def step_d1(run):
    write_summary(comparison(run), candidates(run))


def r_after_scores(step):
    def run_step(run):
        for _, source, name in candidates(run):
            need_scores(source, "C", name)
        r_step(comparison(run), step)
    return run_step


def pca_size(d):
    """Fewest components with at least 95 % of the variance on all healthy windows."""
    full = fit_inputs(d.X_healthy, k=len(ALL_FEATURES)).pca
    return int(np.searchsorted(np.cumsum(full.explained_variance_ratio_), 0.95) + 1), full


def step_e1(run):
    d = run.data
    k, full = pca_size(d)
    share = full.explained_variance_ratio_
    names = [f"PC{i + 1}" for i in range(len(share))]
    pd.DataFrame({"component": names, "explained_variance": share, "cumulative": np.cumsum(share),
                  "kept": np.arange(len(share)) < k}).to_csv(run.work / "E1_pca.csv", index=False)
    loadings = pd.DataFrame(full.components_[:k].T, columns=names[:k])
    loadings.insert(0, "feature", ALL_FEATURES)
    loadings = pd.concat([loadings, pd.DataFrame([["explained_variance", *share[:k]]], columns=loadings.columns)],
                         ignore_index=True)
    loadings.to_csv(run.work / "E1_pca_loadings.csv", index=False)

    # per feature: its share of each kept component, and how much of its variance they retain
    squared = full.components_.T ** 2  # feature x component; each component column adds up to 1
    variance = squared * full.explained_variance_
    total = variance.sum(axis=1)
    retained = 100 * np.divide(variance[:, :k].sum(axis=1), total, out=np.full_like(total, np.nan),
                               where=total > 1e-12)  # empty for a feature that never changes
    summary = pd.DataFrame(100 * squared[:, :k], columns=[f"{n}_share_percent" for n in names[:k]])
    summary.insert(0, "feature", ALL_FEATURES)
    summary.insert(1, "retained_percent", retained)
    summary.insert(2, "largest_share_in", [names[i] for i in squared[:, :k].argmax(axis=1)])
    summary.to_csv(run.work / "E1_pca_summary.csv", index=False)

    inputs = fit_inputs(d.X_healthy, k)
    windows = pd.concat([d.healthy, d.injected], ignore_index=True)
    features = windows[META + ["window_index"]].copy()
    features[names[:k]] = inputs(windows[ALL_FEATURES].to_numpy(float))
    features.to_csv(run.work / "E1_pca_features.csv", index=False)
    print(f"  {k} components keep {np.cumsum(share)[k - 1]:.1%} of the variance")
    print("\n  how much of each feature's variance they retain, lowest first:")
    for row in summary.sort_values("retained_percent").itertuples():
        print(f"    {row.feature:20s} {row.retained_percent:5.1f}%   largest share in {row.largest_share_in}")
    saved(run.work / "E1_pca.csv", "variance of each component")
    saved(run.work / "E1_pca_features.csv", "components of every window")
    saved(run.work / "E1_pca_loadings.csv", "weight of each feature in each component")
    saved(run.work / "E1_pca_summary.csv", "share and retained variance of each feature")


def fixed_and_tuned(run):
    """The two runs behind the eight candidates, after checking that both are complete and up to date."""
    runs = both_runs(run)
    for source in runs.values():
        missing = [n for n in MODELS if not is_done(source, "C", n, None)]
        if missing:
            raise SystemExit(f"STOP: no up-to-date {source.variant} scores for {missing}. "
                             f"Run step C first (--from C).")
    return runs


def combined_run(run):
    """Where the comparison of all eight candidates and its H2b are written."""
    both = Run(run.source, run.results.parent / "combined", which=run.which)
    both.work = both.shared / "combined"
    both.work.mkdir(exist_ok=True)
    both._data = run.data
    return both


def winner(run):
    """The highest-AUC candidate as (label, model, run that holds it).

    h2.py chooses among all eight candidates. H2-short.py and H2-long.py on their own choose
    among their four models.
    """
    eight = run.variant == "original"
    sources = fixed_and_tuned(run) if eight else {}
    path = (combined_run(run) if eight else run).results / "h2a_auc.csv"
    newest = max((s.work / f"C_{n}_done.json" for s in sources.values() for n in MODELS),
                 key=lambda p: p.stat().st_mtime, default=None)
    if not path.exists() or (newest and path.stat().st_mtime < newest.stat().st_mtime):
        first = "--from D1" if eight else "steps D1 to D4"
        raise SystemExit(f"STOP: h2a_auc.csv is missing or older than the scores. Run {first} first.")
    auc = pd.read_csv(path)
    pooled = auc[auc.unit_id == "pooled"]
    label = pooled.loc[pooled.auc.idxmax(), "model"]
    if not eight:
        return label, label, run
    name, kind = label.rsplit("_", 1)
    return label, name, sources[kind]


def step_e2(run):
    label, name, source = winner(run)
    k = pca_size(run.data)[0]
    print(f"  highest AUC: {label}; {k} components")
    if not source.rerun and is_done(source, "E2", name, k):
        print("  already done for this data and these settings (use --rerun to repeat)")
    else:
        score_model(source, name, prefix="E2", k=k)  # a tuned winner keeps its own settings


def step_e3(run):
    label, name, source = winner(run)
    k = pca_size(run.data)[0]
    need_scores(source, "C", name)
    need_scores(source, "E2", name, k)
    out = combined_run(run) if run.variant == "original" else run
    (out.work / "E2_winner.txt").write_text(f"{label}\n{k}\n{name}\n{source.work}\n", encoding="utf-8")
    r_step(out, "h2b")


STEPS = {"A1": ("check the data", step_a1), "A2": ("scale", step_a2), "B1": ("model check", step_b1),
         "C": ("line, FPR, final model and TPR, per candidate", step_c), "D1": ("summary", step_d1),
         "D2": ("Wilcoxon (R)", r_after_scores("wilcoxon")), "D3": ("AUC (R)", r_after_scores("auc")),
         "D4": ("verdict (R)", r_after_scores("verdict")), "E1": ("PCA", step_e1),
         "E2": ("scoring with PCA", step_e2), "E3": ("non-inferiority (R)", step_e3)}


def main(argv=None, run_class=Run):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", choices=["real", "synthetic"], dest="which")
    ap.add_argument("--from", default="A1", dest="start", type=str.upper,
                    choices=list(STEPS) + ["C1", "C2", "C3", "C4"])
    ap.add_argument("--model", choices=list(MODELS), help="step C for one model only (h2.py: fixed and tuned)")
    ap.add_argument("--rerun", action="store_true", help="repeat models that are already done")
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
    results = Path(args.results) if args.results else REPO / "results" / sub / "H2" / run_class.variant
    run = run_class(source, results, only=args.model, rerun=args.rerun, ask=not args.yes, which=args.which)

    start = "C" if args.start.startswith("C") else args.start
    if args.model and start in ("A1", "A2", "B1"):
        start = "C"
    order = list(STEPS)
    end = order.index("E3") if start.startswith("E") else order.index("D4")
    todo = order[order.index(start):end + 1]
    if args.model:
        todo = ["C"]
    for i, key in enumerate(todo):
        name, step = STEPS[key]
        print(f"\nStep {key}: {name}", flush=True)
        step(run)
        if i < len(todo) - 1 and not args.yes and not go_on(f"Continue to step {todo[i + 1]}? [Y/n] "):
            print(f"Stopped. To go on later: python {run.script} --set {args.which} --from {todo[i + 1]}")
            return
    print("\nDone.")


if __name__ == "__main__":
    main()
