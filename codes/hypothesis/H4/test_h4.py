"""Tests on a small made-up data set: python -m unittest test_h4"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "H2"))
import h4  # noqa: E402
import test_h2  # noqa: E402  (the made-up data; it also shortens the autoencoder)
import tuning  # noqa: E402
from h4 import h2  # noqa: E402


def make(folder, visits=2):
    """test_h2's data with visits, UTC times and two sites. Units H0, H1 at A; H2, H3 at B."""
    test_h2.make(folder)
    t = pd.read_csv(folder / "healthy_windows.csv")
    trial = t.trial_id.str.split("/t").str[1].astype(int)
    t["visit_id"] = 1 + trial % visits
    # visit 1 at 23:00 UTC (07:00 in Manila, morning), visit 2 at 06:00 UTC (14:00, afternoon)
    t["timestamp"] = np.where(t.visit_id == 1, "2027-01-03T23:00:00+00:00", "2027-01-04T06:00:00+00:00")
    t["location"] = np.where(t.unit_id.isin(["H0", "H1"]), "A", "B")
    t.to_csv(folder / "healthy_windows.csv", index=False)


class H4Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self.tmp.name) / "a"
        self.args = ["--set", "synthetic", "--features", str(self.root),
                     "--h2-results", str(self.root / "results"), "--results", str(self.root / "h4")]

    def tearDown(self):
        self.tmp.cleanup()

    def run_h2(self):
        args = ["--set", "synthetic", "--yes", "--features", str(self.root), "--results"]
        with contextlib.redirect_stdout(io.StringIO()):
            h2.main(args + [str(self.root / "results" / "original")])
            h2.main(args + [str(self.root / "results" / "short")], tuning.ShortRun)
            h2.main(args + [str(self.root / "results" / "original"), "--from", "F1"])

    def run_h4(self):
        with contextlib.redirect_stdout(io.StringIO()):
            h4.main(self.args)

    def test_needs_h2_first(self):
        make(self.root)
        with self.assertRaises(SystemExit):
            h4.main(self.args)

    def test_three_location_names_stop(self):
        make(self.root)
        t = pd.read_csv(self.root / "healthy_windows.csv")
        t.loc[t.unit_id == "H0", "location"] = "a"
        with self.assertRaises(SystemExit) as stop:
            h4.site_of_units(t, self.root)
        self.assertIn("exactly two sites", str(stop.exception))

    def test_whole_run(self):
        make(self.root)
        self.run_h2()
        before = {p: p.read_bytes() for p in (self.root / "H2").rglob("*") if p.is_file()}
        self.run_h4()
        out = self.root / "h4"

        a = pd.read_csv(out / "h4a_results.csv")
        winner = pd.read_csv(self.root / "results" / "combined" / "h2a_auc.csv")
        winner = winner[winner.unit_id == "pooled"]
        label = winner.model[winner.auc.idxmax()]
        name, kind = label.rsplit("_", 1)
        work = self.root / "H2" / ("short" if kind == "tuned" else "original")
        rates = pd.read_csv(work / f"C_{name}_rates.csv").iloc[0]
        inside = pd.read_csv(work / f"C_{name}_insample.csv").score
        self.assertAlmostEqual(a.fpr_out[0], rates.fpr95)
        self.assertAlmostEqual(a.fpr_in[0], (inside > rates.tau95).mean())  # the cross-validation line
        self.assertAlmostEqual(a.delta_fpr[0], a.fpr_out[0] - a.fpr_in[0])
        self.assertLessEqual(a.lower90[0], a.upper90[0])

        visits = pd.read_csv(out / "h4b_visits.csv")
        self.assertEqual(len(visits), 8)
        self.assertEqual(set(visits[visits.visit_id == 1].period), {"morning"})  # 23:00 UTC
        self.assertEqual(set(visits[visits.visit_id == 2].period), {"afternoon"})
        b = pd.read_csv(out / "h4b_results.csv").set_index("item")
        self.assertEqual(b.units["afternoon minus morning (median over units)"], 4)
        self.assertIn("A minus B", b.index)
        self.assertTrue((out / "h4b_ambient.png").exists())

        first = pd.read_csv(out / "h4a_results.csv"), pd.read_csv(out / "h4b_results.csv")
        self.run_h4()
        pd.testing.assert_frame_equal(first[0], pd.read_csv(out / "h4a_results.csv"))
        pd.testing.assert_frame_equal(first[1], pd.read_csv(out / "h4b_results.csv"))
        self.assertEqual(before, {p: p.read_bytes() for p in (self.root / "H2").rglob("*") if p.is_file()})

        make(self.root, visits=1)  # the one-round floor
        self.run_h2()
        self.run_h4()
        b = pd.read_csv(out / "h4b_results.csv").set_index("item")
        for item in ("temperature, within units (Spearman)", "afternoon minus morning (median over units)"):
            self.assertEqual(b.note[item], "not possible with these visits")


if __name__ == "__main__":
    unittest.main()
