"""Tests of the tuned variants on a small made-up data set: python -m unittest test_tuning"""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

import h2
import tuning
from models import autoencoder
from test_h2 import make

autoencoder.EPOCHS = 2  # speed only


class TuningTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self.tmp.name)
        self.grid = dict(tuning.GRID)
        tuning.GRID.update({n: g[:2] for n, g in self.grid.items()})  # speed only

    def tearDown(self):
        tuning.GRID.update(self.grid)
        self.tmp.cleanup()

    def run_model(self, cls, name="iforest", shift=3.0, folder="a"):
        make(self.root / folder, shift)
        results = self.root / folder / cls.variant
        results.mkdir(parents=True, exist_ok=True)
        run = cls(self.root / folder, results)
        with contextlib.redirect_stdout(io.StringIO()):
            h2.score_model(run, name)
        return run, pd.read_csv(run.work / f"C_{name}_tuning.csv")

    def test_short_tunes_once_and_long_tunes_every_fit(self):
        _, short = self.run_model(tuning.ShortRun)
        _, long = self.run_model(tuning.LongRun)
        self.assertEqual(set(short.fit), {"all"})
        self.assertEqual(long.fit.nunique(), 4 + 6 + 1)  # leave one out, leave two out, final
        self.assertEqual(long.chosen.sum(), 11)

    def test_long_tuning_never_sees_the_left_out_unit(self):
        make(self.root / "a")
        d = h2.Data(self.root / "a")
        before = tuning.gap_table(d, "iforest", ["H1", "H2", "H3"])
        d.X_healthy[d.unit_of_window == "H0"] += 50
        pd.testing.assert_frame_equal(before, tuning.gap_table(d, "iforest", ["H1", "H2", "H3"]))

    def test_injected_data_change_no_choice(self):
        for cls in (tuning.ShortRun, tuning.LongRun):
            with self.subTest(cls.variant):
                _, a = self.run_model(cls, shift=3.0, folder="a")
                _, b = self.run_model(cls, shift=9.0, folder="b")
                np.testing.assert_array_equal(a.chosen, b.chosen)
                np.testing.assert_allclose(a.gap, b.gap)

    def test_selection_rule(self):
        table = pd.DataFrame({"gap": [0.01, 0.02, 0.20], "held_value": [0.50, 0.30, 0.10],
                              "held_fpr": [0.06, 0.07, 0.25], "se_fpr": [0.0, 0.0, 0.0],
                              "se_value": [0.01, 0.01, 0.01]})
        self.assertEqual(tuning.choose("autoencoder", table), 1)  # the lowest error has too big a gap
        self.assertEqual(tuning.choose("iforest", table), 0)      # closest to 5 %
        self.assertEqual(tuning.choose("autoencoder", table.assign(gap=[0.3, 0.2, 0.1])), 2)  # none passes

    def test_whole_run_and_h2b(self):
        make(self.root / "a")
        for cls in (tuning.ShortRun, tuning.LongRun):
            with self.subTest(cls.variant):
                out = self.root / "a" / cls.variant
                common = ["--set", "synthetic", "--yes", "--features", str(self.root / "a"), "--results", str(out)]
                with contextlib.redirect_stdout(io.StringIO()):
                    h2.main(common, cls)
                    h2.main(common + ["--from", "E1"], cls)
                self.assertEqual(len(pd.read_csv(out / "h2a_wilcoxon.csv")), 12)
                self.assertEqual(len(pd.read_csv(out / "h2b_results.csv")), 1)
                self.assertEqual(len(list(out.glob("tuning_time_*.csv"))), 4)

    def test_fixed_and_tuned_together(self):
        make(self.root / "a")
        common = ["--set", "synthetic", "--yes", "--features", str(self.root / "a"),
                  "--results", str(self.root / "a" / "results" / "original")]
        with contextlib.redirect_stdout(io.StringIO()):
            h2.main(common)
            with self.assertRaises(SystemExit):  # no tuned scores yet
                h2.main(common + ["--from", "F1"])
            h2.main(common[:-1] + [str(self.root / "a" / "results" / "short")], tuning.ShortRun)
            h2.main(common + ["--from", "F1"])
        out = self.root / "a" / "results" / "combined"
        with contextlib.redirect_stdout(io.StringIO()):
            h2.main(common + ["--from", "E1"])
        h2b = pd.read_csv(out / "h2b_results.csv")
        auc = pd.read_csv(out / "h2a_auc.csv")
        auc = auc[auc.unit_id == "pooled"]
        self.assertEqual(h2b.model[0], auc.model[auc.auc.idxmax()])  # best of all eight
        self.assertAlmostEqual(h2b.auc_full[0], auc.auc.max())
        # a tuned winner is used with its own settings
        ranked = pd.read_csv(out / "h2a_auc.csv")
        ranked.loc[(ranked.model == "iforest_tuned") & (ranked.unit_id == "pooled"), "auc"] = 2.0
        ranked.to_csv(out / "h2a_auc.csv", index=False)
        with contextlib.redirect_stdout(io.StringIO()):
            h2.main(common + ["--from", "E1"])
        self.assertEqual(pd.read_csv(out / "h2b_results.csv").model[0], "iforest_tuned")
        self.assertTrue((self.root / "a" / "H2" / "short" / "E2_iforest_injected_scores.csv").exists())
        tests = pd.read_csv(out / "h2a_wilcoxon.csv")
        self.assertEqual(len(tests), 24)
        self.assertEqual(tests.model.nunique(), 8)
        # Holm over all 24 at once: the smallest p-value is multiplied by 24
        first = tests.loc[tests.p.idxmin()]
        self.assertAlmostEqual(first.p_holm, min(1.0, 24 * first.p))
        self.assertEqual(len(pd.read_csv(out / "h2a_summary.csv")), 8)
        self.assertIn("H2a:", (out / "h2a_results.txt").read_text())


if __name__ == "__main__":
    unittest.main()
