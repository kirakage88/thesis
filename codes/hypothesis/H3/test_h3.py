"""Tests on a small made-up data set: python -m unittest test_h3"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "H2"))
import h3  # noqa: E402
import pmv  # noqa: E402
import test_h2  # noqa: E402  (the made-up data; it also shortens the autoencoder)
import tuning  # noqa: E402
from h3 import h2  # noqa: E402


def make(folder, speed="0.15"):
    """test_h2's data with room-like ambient values and a measured air speed."""
    test_h2.make(folder)
    rng = np.random.default_rng(2)
    for name in ("healthy_windows.csv", "injected_windows.csv"):
        t = pd.read_csv(folder / name)
        t["ambient_temp_mean"] = rng.normal(26, 1, len(t))
        t["ambient_rh_mean"] = rng.normal(55, 5, len(t))
        t["room_air_speed"] = speed
        t["room_air_speed_method"] = "thermal" if speed else ""
        t.to_csv(folder / name, index=False)


def snapshot(*folders):
    return {p: p.read_bytes() for f in folders for p in sorted(f.rglob("*")) if p.is_file()}


class PmvTest(unittest.TestCase):
    def test_reference_values(self):
        # ISO 7730 Table D.1, rows 1 and 2, as recalled: check them in the standard itself
        value = [pmv.pmv(t, 60, 0.10, met=1.2, clo=0.5) for t in (22.0, 27.0)]
        np.testing.assert_allclose(value, [-0.75, 0.77], atol=0.05)

    def test_nothing_is_blanked_outside_the_limits(self):
        value = pmv.pmv(35.0, 80.0, 0.1)
        self.assertTrue(np.isfinite(value))
        self.assertTrue(pmv.outside_limits(35.0, 80.0, 0.1, value))
        self.assertFalse(pmv.outside_limits(24.0, 50.0, 0.1, pmv.pmv(24.0, 50.0, 0.1)))


class H3Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self.tmp.name) / "a"
        self.common = ["--set", "synthetic", "--yes", "--features", str(self.root),
                       "--h2-results", str(self.root / "results"), "--results", str(self.root / "h3")]

    def tearDown(self):
        self.tmp.cleanup()

    def run_h2(self):
        args = ["--set", "synthetic", "--yes", "--features", str(self.root), "--results"]
        h2.main(args + [str(self.root / "results" / "original")])
        h2.main(args + [str(self.root / "results" / "short")], tuning.ShortRun)
        h2.main(args + [str(self.root / "results" / "original"), "--from", "F1"])

    def test_blank_air_speed_stops(self):
        make(self.root, speed="")
        with self.assertRaises(SystemExit) as stop:
            h3.main(self.common + ["--air-speed", "column"])
        self.assertIn("room_air_speed", str(stop.exception))

    def test_needs_h2_first(self):
        make(self.root)
        with self.assertRaises(SystemExit):
            h3.main(self.common + ["--air-speed", "column"])

    def test_whole_run_fixed_and_tuned(self):
        make(self.root)
        with contextlib.redirect_stdout(io.StringIO()):
            self.run_h2()
        before = snapshot(self.root / "H2", self.root / "results")

        data = h3.PmvData(h2.Data(self.root), "column")
        self.assertEqual(data.X_healthy.shape[1], 17)

        with contextlib.redirect_stdout(io.StringIO()):
            h3.main(self.common + ["--air-speed", "column"])
        first = pd.read_csv(self.root / "h3" / "h3_results.csv")
        self.assertEqual(first.pairs[0], 36)
        self.assertAlmostEqual(first.delta_auc[0], first.auc_pmv[0] - first.auc_raw[0])
        self.assertEqual(list(pd.read_csv(self.root / "h3" / "h3_sensitivity.csv").version),
                         ["clo05", "clo10", "const01"])
        sens = pd.read_csv(self.root / "h3" / "h3_sensitivity.csv")
        np.testing.assert_allclose(sens.delta_auc, sens.auc_version - first.auc_raw[0])
        np.testing.assert_allclose(sens.change_from_main, sens.auc_version - first.auc_pmv[0])
        with contextlib.redirect_stdout(io.StringIO()):
            h3.main(self.common + ["--air-speed", "column"])  # a rerun gives the same numbers
        pd.testing.assert_frame_equal(first, pd.read_csv(self.root / "h3" / "h3_results.csv"))
        self.assertEqual(before, snapshot(self.root / "H2", self.root / "results"))  # H2 is untouched

        # make a tuned candidate the winner: its saved settings are used
        ranked_path = self.root / "results" / "combined" / "h2a_auc.csv"
        ranked = pd.read_csv(ranked_path)
        ranked.loc[(ranked.model == "ocsvm_tuned") & (ranked.unit_id == "pooled"), "auc"] = 2.0
        ranked.to_csv(ranked_path, index=False)
        before = snapshot(self.root / "H2", self.root / "results")
        with contextlib.redirect_stdout(io.StringIO()):
            h3.main(self.common + ["--air-speed", "constant"])
        info = (self.root / "h3" / "h3_results.txt").read_text()
        self.assertIn("model: ocsvm_tuned, tuned settings", info)
        self.assertIn("constant 0.1 m/s", info)
        self.assertEqual(len(pd.read_csv(self.root / "h3" / "h3_sensitivity.csv")), 2)
        self.assertEqual(before, snapshot(self.root / "H2", self.root / "results"))


if __name__ == "__main__":
    unittest.main()
