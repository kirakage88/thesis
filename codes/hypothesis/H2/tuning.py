"""Hyperparameter tuning for H2-short.py and H2-long.py (grid search with the gap computation).

short: each model is tuned once on all healthy units; every fit then uses those settings.
long:  every fit tunes again on its own training units, so the unit being judged has no say.

Plan: documents/plans/H2/2026-12-26_h2_hyperparameter_tuning.md
"""
import hashlib
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.mixture import GaussianMixture
from sklearn.svm import OneClassSVM

import h2
from models import MODELS, autoencoder
from models.common import SEED, fit_inputs, line, trial_median

GROUPS = 5
GAP_LIMIT = 0.05
TARGET = 0.05

# every list is in order of simplicity: on a tie the earlier combination wins
GRID = {
    "iforest": [{"samples": s, "trees": t} for s in (64, 128, 256, 512) for t in (100, 200)],
    "ocsvm": [{"gamma_times": g, "nu": n} for g in (0.125, 0.25, 0.5, 1.0, 2.0)
              for n in (0.01, 0.05, 0.1, 0.15, 0.2)],
    "gmm": [{"components": c, "covariance": v} for c in (1, 2, 3, 4, 5) for v in ("spherical", "diag", "full")],
    "autoencoder": [{"middle": m, "weight_decay": w} for m in (2, 3, 6) for w in (0.1, 0.01, 0.0001)],
}


def fit_with(name, X, settings, log=None):
    """Fit one model with the given settings; MODELS[name].score() reads the result."""
    if name == "iforest":
        return IsolationForest(n_estimators=settings["trees"], max_samples=min(settings["samples"], len(X)),
                               random_state=SEED).fit(X)
    if name == "ocsvm":
        times = settings["gamma_times"]
        gamma = "scale" if times == 1 else times / (X.shape[1] * X.var())  # times sklearn's "scale"
        return OneClassSVM(kernel="rbf", gamma=gamma, nu=settings["nu"]).fit(X)
    if name == "gmm":
        return GaussianMixture(settings["components"], covariance_type=settings["covariance"],
                               random_state=SEED).fit(X)
    before = autoencoder.MIDDLE, autoencoder.WEIGHT_DECAY
    autoencoder.MIDDLE, autoencoder.WEIGHT_DECAY = settings["middle"], settings["weight_decay"]
    try:
        return autoencoder.fit(X, log=log)
    finally:
        autoencoder.MIDDLE, autoencoder.WEIGHT_DECAY = before


def gap_table(d, name, units):
    """The gap computation for every combination, using only the windows of `units`."""
    if len(units) < 2:
        raise SystemExit("STOP: tuning needs at least 2 training units (4 healthy units in the whole set).")
    order = np.random.RandomState(SEED).permutation(sorted(units))
    folds = []
    for held in np.array_split(order, min(GROUPS, len(order))):
        train = d.X_healthy[np.isin(d.unit_of_window, [u for u in order if u not in held])]
        held = d.X_healthy[np.isin(d.unit_of_window, held)]
        inputs = fit_inputs(train)
        folds.append((inputs(train), inputs(held)))

    rows = []
    for number, settings in enumerate(GRID[name]):
        per_fold = []
        for train, held in folds:
            model = fit_with(name, train, settings)
            train_scores, held_scores = MODELS[name].score(model, train), MODELS[name].score(model, held)
            limit = line(trial_median(train_scores), 95)
            value = (held_scores.mean() if name == "autoencoder" else     # rebuild error, lower is better
                     -held_scores.mean() if name == "gmm" else np.nan)    # log-likelihood, higher is better
            per_fold.append(((trial_median(train_scores) > limit).mean(),
                             (trial_median(held_scores) > limit).mean(), value))
        per_fold = np.array(per_fold)
        train_fpr, held_fpr, value = per_fold.mean(axis=0)
        se = per_fold.std(axis=0, ddof=1) / np.sqrt(len(per_fold))
        rows.append({"combination": number, "settings": repr(settings), "train_fpr": train_fpr,
                     "held_fpr": held_fpr, "gap": held_fpr - train_fpr, "held_value": value,
                     "se_fpr": se[1], "se_value": se[2]})
    return pd.DataFrame(rows)


def choose(name, table):
    """Index of the chosen row. Rows are in order of simplicity."""
    passing = table[table.gap <= GAP_LIMIT + 1e-12]
    if passing.empty:
        return int(table.gap.idxmin())
    if name == "autoencoder":
        best = passing.held_value.idxmin()
        ok = passing.held_value <= passing.held_value[best] + passing.se_value[best]
    elif name == "gmm":
        best = passing.held_value.idxmax()
        ok = passing.held_value >= passing.held_value[best] - passing.se_value[best]
    else:
        distance = (passing.held_fpr - TARGET).abs()
        best = distance.idxmin()
        ok = distance <= distance[best] + passing.se_fpr[best] + 1e-12
    return int(passing[ok].index[0])


class TunedRun(h2.Run):
    """One choice per fit is kept in <prefix C>_<model>_tuning.csv, so a stopped run goes on."""

    def tag(self, name):
        return self.variant + repr(GRID[name]) + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

    def _path(self, name):
        return self.work / f"C_{name}_tuning.csv"

    def _signature(self, name):
        return h2.signature(self.data, MODELS[name], None, self.tag(name))[:16]

    def _table(self, name):
        """Saved tuning rows that still match the data, the grid and the code."""
        path = self._path(name)
        if path.exists():
            table = pd.read_csv(path)
            if (table.signature == self._signature(name)).all():
                return table
            path.unlink()
        return None

    def tune(self, name, key, units):
        """Settings for the fit called `key`, tuning on `units` unless that was done already."""
        table = self._table(name)
        if table is None or key not in set(table.fit):
            start = time.time()
            new = gap_table(self.data, name, units)
            new["chosen"] = new.index == choose(name, new)
            new.insert(0, "fit", key)
            new["seconds"] = time.time() - start  # of the whole fit, repeated on each of its rows
            new["signature"] = self._signature(name)
            new.to_csv(self._path(name), mode="a", header=table is None, index=False)
            row = new[new.chosen].iloc[0]
            print(f"    tuned [{key}] {row.settings}  gap {row.gap:+.1%}  {row.seconds:.1f}s", flush=True)
            table = self._table(name)
        chosen = table[(table.fit == key) & table.chosen].iloc[0]
        return GRID[name][int(chosen.combination)]

    def key(self, left_out):
        raise NotImplementedError

    def fit_model(self, name, X, left_out, k, log=None):
        key = self.key(left_out)
        units = [u for u in self.data.units if u not in left_out]
        # the PCA fits (k given) reuse the choice of the matching 20-feature fit
        return fit_with(name, X, self.tune(name, key, units), log)

    def start_model(self, name, k):
        if k is None and self.rerun and self._path(name).exists():
            self._path(name).unlink()

    def finish_model(self, name, k):
        if k is not None:
            return
        table = self._table(name)
        fits = table.drop_duplicates("fit")
        chosen = table[table.chosen]
        pd.DataFrame([{"model": name, "tuned_fits": len(fits), "tuning_seconds": round(fits.seconds.sum(), 1)}]
                     ).to_csv(self.results / f"tuning_time_{name}.csv", index=False)
        counts = chosen.settings.value_counts().rename_axis("settings").reset_index(name="times_chosen")
        counts.to_csv(self.results / f"tuning_chosen_{name}.csv", index=False)
        print(f"  [{name}] TUNING TIME {fits.seconds.sum():.1f}s for {len(fits)} tuned fit(s); "
              f"most chosen: {counts.settings[0]} ({counts.times_chosen[0]}/{len(fits)})", flush=True)


class ShortRun(TunedRun):
    variant, script = "short", "H2-short.py"

    def key(self, left_out):
        return "all"

    def tune(self, name, key, units):
        return super().tune(name, key, self.data.units)  # once, on all healthy units


class LongRun(TunedRun):
    variant, script = "long", "H2-long.py"

    def key(self, left_out):
        return "+".join(sorted(left_out)) or "final"
