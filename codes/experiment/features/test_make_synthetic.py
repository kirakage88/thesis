"""python -m unittest test_make_synthetic"""
import unittest

import numpy as np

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

    def test_fault_only_in_post(self):
        def change(table, fault):
            t = table[table.fault_type == fault].groupby("phase").vib_rms.mean()
            return t["post"] - t["pre"]
        self.assertAlmostEqual(change(self.data["injected"], "loose_front_panel"), 0.06, delta=0.005)
        none = ms.build(self.reference, strength=0)["injected"]
        self.assertAlmostEqual(change(none, "loose_front_panel"), 0, delta=0.005)


if __name__ == "__main__":
    unittest.main()
