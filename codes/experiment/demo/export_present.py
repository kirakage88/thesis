"""Writes present_bundle.json for the Chapter 3 presentation page from the saved H2 outputs.

    python codes/experiment/demo/export_present.py                 synthetic outputs (default)
    python codes/experiment/demo/export_present.py --set real

It fits nothing: the models are read from the .joblib files that h2.py saved, the numbers on the
screens from its result tables. Plan: documents/plans/2026-12-30_chapter3_presentation_demo.md
"""
import argparse
import ast
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
H2 = REPO / "codes" / "hypothesis" / "H2"
sys.path[:0] = [str(H2), str(H2.parent / "H1"), str(H2.parent / "H3"),
                str(REPO / "codes" / "experiment" / "features")]

import extract_features as ef  # noqa: E402
import pmv  # noqa: E402
from h1 import ALL_FEATURES, FEATURES  # noqa: E402
from models import MODELS  # noqa: E402

OUT = REPO / "dashboards" / "src" / "present" / "present_bundle.json"
FIXTURE = REPO / "dashboards" / "tests" / "present_fixture.json"
NAMES = ["iforest", "ocsvm", "gmm", "autoencoder"]
KINDS = {"fixed": "original", "tuned": "short"}  # the folder that holds each run
PMV_COLUMNS = [f for f in ALL_FEATURES if f not in FEATURES["ambient"]]  # after the one PMV column


def iforest(model):
    trees = []
    for tree, chosen in zip(model.estimators_, model.estimators_features_):
        t = tree.tree_
        feature = [int(chosen[f]) if f >= 0 else -1 for f in t.feature]
        trees.append([feature, t.threshold.tolist(), t.children_left.tolist(), t.children_right.tolist(),
                      t.n_node_samples.tolist()])
    return {"trees": trees, "samples": int(model.max_samples_)}


def ocsvm(model):
    return {"vectors": model.support_vectors_.tolist(), "alpha": model.dual_coef_[0].tolist(),
            "gamma": float(model._gamma), "intercept": float(model.intercept_[0])}


def gmm(model):
    """Precision Cholesky factors as full matrices, whatever the covariance type."""
    k, d = model.means_.shape
    p = model.precisions_cholesky_
    if model.covariance_type == "diag":
        p = [np.diag(row) for row in p]
    elif model.covariance_type == "spherical":
        p = [np.eye(d) * v for v in p]
    elif model.covariance_type == "tied":
        p = [p] * k
    return {"weights": model.weights_.tolist(), "means": model.means_.tolist(),
            "factors": [np.asarray(m).tolist() for m in p], "covariance": model.covariance_type}


def autoencoder(net):
    return {"layers": [{"weight": m.weight.detach().numpy().astype(float).tolist(),
                        "bias": m.bias.detach().numpy().astype(float).tolist()}
                       for m in net if hasattr(m, "weight")]}


EXPORT = {"iforest": iforest, "ocsvm": ocsvm, "gmm": gmm, "autoencoder": autoencoder}


def rows(path):
    """A CSV as a list of dictionaries, empty cells as None; None when the file is not there."""
    if not path.exists():
        return None
    return json.loads(pd.read_csv(path).to_json(orient="records", double_precision=15))


def saved_candidate(work, prefix, name):
    """(candidate for the bundle, the (inputs, model) pair) from one finished run."""
    inputs, model = joblib.load(work / f"{prefix}_{name}_model.joblib")
    rates = rows(work / f"{prefix}_{name}_rates.csv")[0]
    out = {"model": name, "mean": inputs.mean.tolist(), "sd": inputs.sd.tolist(),
           "tau95": rates["tau95"], "tpr95": rates["tpr95"], "fpr95": rates["fpr95"],
           "params": EXPORT[name](model)}
    if inputs.pca is not None:
        out["pca"] = {"mean": inputs.pca.mean_.tolist(), "components": inputs.pca.components_.tolist()}
    return out, (inputs, model)


def score_tables(work, prefix, name):
    """The saved trial scores behind the training and result screens."""
    healthy = pd.read_csv(work / f"{prefix}_{name}_healthy_scores.csv")
    flags = pd.read_csv(work / f"{prefix}_{name}_fpr_trials.csv")
    injected = pd.read_csv(work / f"{prefix}_{name}_injected_scores.csv")
    units = sorted(healthy.unit_id.unique())
    return {
        "healthy": [[units.index(u), float(s)] for u, s in zip(healthy.unit_id, healthy.score)],
        "nested": [{"tau": float(g.tau95.iloc[0]), "scores": g.score.tolist()}
                   for g in (flags[flags.unit_id == u] for u in units)],
        "injected": [[f, p, None if pd.isna(i) else str(i), float(s), u] for f, p, i, s, u in
                     zip(injected.fault_type, injected.phase, injected.pair_id, injected.score, injected.unit_id)],
    }


def tuning(work, name):
    path = work / f"C_{name}_tuning.csv"
    if not path.exists():
        return None
    table = pd.read_csv(path)
    table = table[table.fit == "all"]
    return [{**ast.literal_eval(r.settings), "gap": float(r.gap), "chosen": bool(r.chosen)} for r in table.itertuples()]


def recorded(path):
    """The pre and post trials of the recorded unit(s), six windows each, for Random and Pre-fill."""
    if not path.exists():
        return []
    table = pd.read_csv(path).sort_values(["unit_id", "trial_id", "window_index"])
    table = table[table.phase.isin(["pre", "post"])]
    out = []
    for trial, g in table.groupby("trial_id", sort=True):
        values = g[ALL_FEATURES].to_numpy(float)
        if len(g) == 6 and np.isfinite(values).all():
            out.append({"fault": g.fault_type.iloc[0], "phase": g.phase.iloc[0], "windows": values.tolist()})
    return out


def signals(data, trial_id):
    """The raw signals of one recorded trial, calibrated as extract_features does, and its six feature rows."""
    folder = Path(data) / trial_id
    if not (folder / "metadata.json").exists():
        return None
    cfg = ef.load_config(REPO / "codes" / "experiment" / "features" / "calibration.json")
    rows = ef.trial_rows(folder, cfg)
    series = lambda name, column, key: ef.linear(
        ef.read_fixed_rate(folder, name, [column])[column], cfg, key)
    probes = ef.read_csv(folder, "probes", ["t_ms", "probe_A", "probe_B", "probe_C"])
    v = cfg["vibration"]
    vib = ef.read_fixed_rate(folder, "vibration", ["ax", "ay", "az"])
    xyz = np.column_stack([vib[a].to_numpy(float) / v["counts_per_g"] * v["g"] - v["offsets_ms2"][a]
                           for a in ("ax", "ay", "az")])
    xyz -= xyz.mean(axis=0)
    axis = int(np.argmax(xyz.var(axis=0)))
    buckets = xyz[:, axis].reshape(-1, 10)  # the lowest and highest of every 0.1 s, so that no peak is lost
    short = lambda values: np.round(values, 4).tolist()
    return {
        "trial": trial_id,
        "ambient_temp": short(series("ambient", "temperature", "temperature")),
        "ambient_rh": short(series("ambient", "rh", "rh")),
        **{role: short(ef.linear(probes[f"probe_{letter}"], cfg, f"probe_{letter}"))
           for role, letter in cfg["probe_roles"].items()},
        "current": short(series("current", "current_rms", "current")),
        "airflow": short(series("airflow", "airflow", "airflow")),
        "vibration": short(np.column_stack([buckets.min(axis=1), buckets.max(axis=1)]).ravel()),
        "vib_axis": "xyz"[axis],
        "windows": [[row[f] for f in ALL_FEATURES] for row in rows],
    }


def pmv_inputs(windows):
    """20 features -> the 17 of the PMV version (constant 0.1 m/s, as H3 was run)."""
    at = ALL_FEATURES.index
    value = pmv.pmv(windows[:, at("ambient_temp_mean")], windows[:, at("ambient_rh_mean")], pmv.CONSTANT_SPEED)
    return np.column_stack([value, windows[:, [at(f) for f in PMV_COLUMNS]]])


def stale_results(h2b, h3, h4a, pooled, summary):
    """The hypotheses whose saved results were made from other H2 results than the current ones."""
    best = max(pooled, key=lambda r: r["auc"]) if pooled else None
    def other(value, now):
        return now is None or abs(value - now) > 1e-6
    out = []
    if h3 and best and other(h3[0]["auc_raw"], best["auc"]):
        out.append("H3")
    rate = next((r["fpr95"] for r in summary or [] if best and r["model"] == best["model"]), None)
    if h4a and other(h4a[0]["fpr_out"], rate):
        out.append("H4")
    return out


def stale_pca(h2b, pooled):
    """True when H2b was run on other data than H2a: its full-feature AUC no longer matches."""
    if not h2b:
        return False
    now = [r["auc"] for r in pooled if r["model"] == h2b[0]["model"]]
    return not now or abs(now[0] - h2b[0]["auc_full"]) > 1e-6


def build(data_set="synthetic", features=None, results=None, recordings=None):
    """(bundle, {candidate id: (inputs, model)}) for one data set."""
    synthetic = data_set == "synthetic"
    features = features or REPO / "experiment" / "features" / ("synthetic" if synthetic else "")
    results = results or REPO / "results" / ("synthetic" if synthetic else "") / "H2"
    recordings = recordings or REPO / "experiment" / "features" / "injected_windows.csv"
    work = features / "H2"
    missing = [str(work / KINDS[k] / f"C_{n}_model.joblib") for n in NAMES for k in KINDS
               if not (work / KINDS[k] / f"C_{n}_model.joblib").exists()]
    if missing:
        raise SystemExit("STOP: run h2.py first. Missing:\n  " + "\n  ".join(missing))

    fitted, candidates, scores = {}, {}, {}
    for name in NAMES:
        for kind, folder in KINDS.items():
            key = f"{name}_{kind}"
            candidates[key], fitted[key] = saved_candidate(work / folder, "C", name)
            scores[key] = score_tables(work / folder, "C", name)

    combined = results / "combined"
    auc = rows(combined / "h2a_auc.csv")
    pooled = [r for r in auc or [] if r["unit_id"] == "pooled"]
    best = max(pooled, key=lambda r: r["auc"])["model"] if pooled else None
    pca = None
    if best:
        name, kind = best.rsplit("_", 1)
        folder = work / KINDS[kind]
        if (folder / f"E2_{name}_model.joblib").exists():
            pca, fitted["pca"] = saved_candidate(folder, "E2", name)
            pca["of"] = best
            scores["pca"] = score_tables(folder, "E2", name)
            share = pd.read_csv(folder / "E1_pca.csv")
            pca["explained"] = share.explained_variance.tolist()

    healthy = pd.read_csv(features / "healthy_windows.csv")
    units = sorted(healthy.unit_id.unique())
    X = healthy[ALL_FEATURES].to_numpy(float)
    scaler = pd.read_csv(work / "A2_scaler.csv").set_index("feature").loc[ALL_FEATURES]
    # the picture of the data: the first two or three principal directions, of a sample of healthy windows
    z = (X - scaler.healthy_mean.to_numpy()) / scaler.healthy_sd.to_numpy()
    _, _, axes = np.linalg.svd(z - z.mean(axis=0), full_matrices=False)
    view = {"mean": z.mean(axis=0).tolist(), "axes": axes[:3].tolist(),
            "cloud": np.round((z[::max(1, len(z) // 400)] - z.mean(axis=0)) @ axes[:3].T, 3).tolist()}

    h2b = rows(combined / "h2b_results.csv")
    summary = rows(combined / "h2a_summary.csv")
    h3 = rows(results.parent / "H3" / "h3_results.csv")
    h4a = rows(results.parent / "H4" / "h4a_results.csv")
    pmv_model = None
    if best:
        name = best.rsplit("_", 1)[0]
        if (features / "H3" / f"H3_{name}_model.joblib").exists():
            pmv_model, fitted["h3"] = saved_candidate(features / "H3", "H3", name)
    recorded_trials = recorded(recordings)
    first = None
    if recordings.exists():
        table = pd.read_csv(recordings)
        pre = sorted(table[table.phase == "pre"].trial_id)
        first = signals(REPO / "experiment" / "data", pre[0]) if pre else None
    bundle = {
        "pca_stale": stale_pca(h2b, pooled),
        "stale": stale_results(h2b, h3, h4a, pooled, summary),
        "pmv": pmv_model, "signals": first,
        "h3": {"results": h3, "rates": rows(results.parent / "H3" / "h3_rates.csv")},
        "h4": {"a": h4a, "units": rows(results.parent / "H4" / "h4a_per_unit.csv"),
               "b": rows(results.parent / "H4" / "h4b_results.csv"),
               "visits": rows(results.parent / "H4" / "h4b_visits.csv")},
        "simulated": synthetic, "features": ALL_FEATURES, "units": units, "best": best,
        "scaler": {"mean": scaler.healthy_mean.tolist(), "sd": scaler.healthy_sd.tolist()},
        "view": view, "candidates": candidates, "pca": pca, "scores": scores,
        "recorded": recorded_trials,
        "tables": {
            "auc": auc,
            "threshold": rows(combined / "h2a_auc_threshold.csv"),
            "summary": summary,
            "wilcoxon": rows(combined / "h2a_wilcoxon.csv"),
            "h2b": h2b,
        },
        "tuning": {n: tuning(work / "short", n) for n in NAMES},
    }
    return bundle, fitted


def python_scores(fitted, windows):
    """What the Python models say, window by window: the page has to agree."""
    out = {}
    for key, (inputs, model) in fitted.items():
        given = pmv_inputs(windows) if key == "h3" else windows
        name = key.rsplit("_", 1)[0] if key not in ("pca", "h3") else None
        if name is None:
            name = next(n for n in NAMES if type(model) is type(fitted[f"{n}_fixed"][1]))
        out[key] = MODELS[name].score(model, inputs(given)).tolist()
    return out


def fixture(bundle, fitted, data_set="synthetic", features=None):
    features = features or REPO / "experiment" / "features" / ("synthetic" if data_set == "synthetic" else "")
    windows = []
    for name, step in (("healthy_windows.csv", 397), ("injected_windows.csv", 97)):
        windows += pd.read_csv(features / name)[ALL_FEATURES].iloc[::step].to_numpy(float).tolist()
    for trial in bundle["recorded"][::9]:
        windows += trial["windows"]
    array = np.array(windows)
    return {"windows": windows, "scores": python_scores(fitted, array), "pmv": pmv_inputs(array)[:, 0].tolist()}


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print(f"  wrote {path}  ({path.stat().st_size / 1e6:.1f} MB)")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--set", choices=("synthetic", "real"), default="synthetic", dest="data_set")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--fixture", type=Path, default=FIXTURE, help="scores for the TypeScript parity test")
    args = parser.parse_args(argv)
    bundle, fitted = build(args.data_set)
    write(args.out, bundle)
    write(args.fixture, fixture(bundle, fitted, args.data_set))
    print(f"  highest AUC: {bundle['best']}; recorded trials: {len(bundle['recorded'])}")
    if bundle["stale"]:
        print(f"  WARNING: {' and '.join(bundle['stale'])} results are older than the H2 results. Run them again and export.")
    if bundle["pca_stale"]:
        print("  WARNING: the PCA results (H2b) are older than the H2a results. Run h2.py --from E1 and export again.")


if __name__ == "__main__":
    main()
