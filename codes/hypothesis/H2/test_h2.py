"""Tests on a small made-up data set: python -m unittest test_h2"""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

import h2
import tuning
from models import MODELS, autoencoder

autoencoder.EPOCHS = 3  # speed only


def windows(unit, unit_type, trial, phase, fault, pair, shift, rng):
    rows = []
    for w in range(6):
        row = {"unit_id": unit, "unit_type": unit_type, "visit_id": 1, "trial_id": trial, "window_index": w,
               "phase": phase, "fault_type": fault, "pair_id": pair}
        row.update({f: rng.normal(shift, 1.0) for f in h2.ALL_FEATURES})
        rows.append(row)
    return rows


def make(folder, injected_shift=3.0):
    rng = np.random.default_rng(1)
    healthy, injected = [], []
    for u in range(4):
        for t in range(5):
            healthy += windows(f"H{u}", "healthy", f"H{u}/t{t}", "normal", "none", "", 0.0, rng)
    for u in range(3):
        for fault in h2.FAULTS:
            for phase, shift in (("pre", 0.0), ("post", injected_shift)):
                for p in range(4):
                    injected += windows(f"I{u}", "injected", f"I{u}/{fault}/{phase}{p}", phase, fault,
                                        f"p{p}", shift, rng)
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(healthy).to_csv(folder / "healthy_windows.csv", index=False)
    pd.DataFrame(injected).to_csv(folder / "injected_windows.csv", index=False)


def quiet(*args):
    with contextlib.redirect_stdout(io.StringIO()):
        h2.main(list(args))


class Recorder:
    """A stand-in model that remembers what it was fitted on: the score is the window's first value."""
    NAME = "iforest"
    __file__ = h2.MODELS["iforest"].__file__

    def __init__(self):
        self.fits = []

    def fit(self, X, log=None):
        self.fits.append(len(X))
        return None

    def score(self, model, X):
        return X[:, 0]


class H2Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_model(self, name, shift=3.0, folder="a"):
        make(self.root / folder, shift)
        run = h2.Run(self.root / folder, self.root / folder / "results")
        with contextlib.redirect_stdout(io.StringIO()):
            h2.score_model(run, name)
        return run

    def test_left_out_units_are_never_fitted(self):
        make(self.root / "a")
        run = h2.Run(self.root / "a", self.root / "r")
        seen = []
        real_fit_inputs, real = h2.fit_inputs, MODELS["iforest"]

        def spy(train, k=None):
            seen.append(train)
            return real_fit_inputs(train, k)

        recorder = Recorder()
        h2.fit_inputs, MODELS["iforest"] = spy, recorder
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                h2.score_model(run, "iforest")
        finally:
            h2.fit_inputs, MODELS["iforest"] = real_fit_inputs, real
        d = run.data
        units = [frozenset(d.unit_of_window[np.isin(d.X_healthy[:, 0], train[:, 0])]) for train in seen]
        left_out = [set(d.units) - u for u in units]
        # 4 turns leaving one out, 6 pairs leaving two out, 1 final fit
        self.assertEqual(sorted(len(s) for s in left_out), [0] + [1] * 4 + [2] * 6)
        self.assertEqual(recorder.fits, [len(t) for t in seen])

    def test_nested_line_ignores_the_judged_unit(self):
        run = self.run_model("iforest")
        before = pd.read_csv(run.work / "C_iforest_fpr_trials.csv")
        healthy = pd.read_csv(self.root / "a" / "healthy_windows.csv")
        healthy.loc[healthy.unit_id == "H0", h2.ALL_FEATURES] += 50
        healthy.to_csv(self.root / "a" / "healthy_windows.csv", index=False)
        with contextlib.redirect_stdout(io.StringIO()):
            h2.score_model(h2.Run(self.root / "a", self.root / "r"), "iforest")
        after = pd.read_csv(run.work / "C_iforest_fpr_trials.csv")
        judged = before.unit_id == "H0"
        np.testing.assert_allclose(before[judged].tau95, after[judged].tau95)

    def test_injected_data_do_not_move_the_line(self):
        a = self.run_model("gmm", 3.0, "a")
        b = self.run_model("gmm", 9.0, "b")
        rates = [pd.read_csv(r.work / "C_gmm_rates.csv") for r in (a, b)]
        np.testing.assert_allclose(rates[0].tau95, rates[1].tau95)

    def test_rerun_is_identical(self):
        for name in MODELS:
            with self.subTest(name):
                a = self.run_model(name, folder="a")
                b = self.run_model(name, folder="b")
                first, second = (pd.read_csv(r.work / f"C_{name}_injected_scores.csv") for r in (a, b))
                np.testing.assert_allclose(first.score, second.score)

    def test_whole_run(self):  # one command: eight candidates. H2b: see test_tuning
        make(self.root / "a")
        results = self.root / "a" / "results"
        common = ["--set", "synthetic", "--yes", "--features", str(self.root / "a"),
                  "--results", str(results / "original")]
        grid = dict(tuning.GRID)
        tuning.GRID.update({n: g[:2] for n, g in grid.items()})  # speed only
        try:
            quiet(*common)
        finally:
            tuning.GRID.update(grid)
        tests = pd.read_csv(results / "combined" / "h2a_wilcoxon.csv")
        self.assertEqual(len(tests), 24)
        self.assertEqual(tests.model.nunique(), 8)
        # Holm over all 24 at once: the smallest p-value is multiplied by 24
        first = tests.loc[tests.p.idxmin()]
        self.assertAlmostEqual(first.p_holm, min(1.0, 24 * first.p))
        self.assertEqual(len(pd.read_csv(results / "combined" / "h2a_summary.csv")), 8)
        self.assertIn("H2a:", (results / "combined" / "h2a_results.txt").read_text())
        auc = pd.read_csv(results / "combined" / "h2a_auc.csv")
        self.assertTrue((auc[auc.unit_id == "pooled"].auc > 0.8).all())


if __name__ == "__main__":
    unittest.main()
