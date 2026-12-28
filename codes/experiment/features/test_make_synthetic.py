"""python -m unittest test_make_synthetic"""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

import make_synthetic as ms
from extract_features import FEATURE_COLUMNS, META_COLUMNS


class Synthetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(0)
        base = np.array([30, .01, 55, .5, 33, .03, 24, .03, 18, .03, 9, .03, 4.3, .08, 0, .19, -1, 22.7, .8, .3])
        cls.reference = base + rng.normal(0, .01, (8, 6, 20))
        cls.data = ms.build(cls.reference)

    def test_design_and_columns(self):
        h, i = self.data["healthy"], self.data["injected"]
        self.assertEqual((len(h), len(i)), (4800, 3240))
        for t in (h, i):
            self.assertEqual(list(t.columns), META_COLUMNS + FEATURE_COLUMNS)
            self.assertFalse(t[FEATURE_COLUMNS].isna().any().any())
            self.assertTrue((t.groupby("trial_id").size() == 6).all())
            np.testing.assert_allclose(t.delta_t_mean, t.inlet_temp_mean - t.outlet_temp_mean)
        pairs = i[i.phase != "recovery"].groupby(["unit_id", "fault_type", "pair_id"]).phase.nunique()
        self.assertEqual((len(pairs), pairs.min()), (180, 2))

    def test_rerun_identical(self):
        self.assertTrue(ms.build(self.reference)["injected"].equals(self.data["injected"]))

    def test_reference_is_settled_pre_trials_without_visit_offsets(self):
        rows = [{"unit_id": "INJ-1", "visit_id": v, "phase": phase, "trial_id": f"v{v}{phase}{k}",
                 "timestamp": f"2026-12-21T12:{k:02d}", "window_index": w,
                 **{c: 10.0 * v + (99 if phase == "post" or k < ms.SKIP_FIRST else k) for c in FEATURE_COLUMNS}}
                for v in (2, 3) for phase in ("pre", "post") for k in range(6) for w in range(6)]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "windows.csv"
            pd.DataFrame(rows).to_csv(path, index=False)
            reference = ms.load_reference(path)
        self.assertEqual(reference.shape, (4, 6, 20))
        # trials 4 and 5 of each visit, centred on (24.5 + 34.5) / 2
        np.testing.assert_allclose(reference[:, 0, 0], [29, 30, 29, 30])

    def test_fault_only_in_post(self):
        def change(data, fault):
            t = data["injected"]
            t = t[t.fault_type == fault].groupby("phase").vib_rms.mean()
            return (t["post"] - t["pre"]) / data["healthy"].vib_rms.std()
        self.assertAlmostEqual(change(self.data, "blower_imbalance"), 14, delta=2)
        self.assertAlmostEqual(change(self.data, "blocked_return_air"), 0, delta=0.2)
        self.assertAlmostEqual(change(ms.build(self.reference, strength=0), "blower_imbalance"), 0, delta=0.2)

    def test_imbalance_is_vibration_only_and_above_4_sd(self):
        h, i = self.data["healthy"], self.data["injected"]
        z = (i[FEATURE_COLUMNS] - h[FEATURE_COLUMNS].mean()).abs() / h[FEATURE_COLUMNS].std()
        imbalance = i.fault_type == "blower_imbalance"
        vibration = z[["vib_rms", "vib_kurtosis", "vib_peak_freq"]].mean(axis=1)
        post = imbalance & (i.phase == "post")
        self.assertGreater(vibration[post].groupby(i.trial_id[post]).median().min(), 4)
        self.assertEqual(set(ms.FAULT_EFFECTS["blower_imbalance"]), {"vib_rms"})


if __name__ == "__main__":
    unittest.main()
