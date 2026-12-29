"""python -m unittest test_export_present   (needs the synthetic H2 outputs)"""
import unittest

import numpy as np

import export_present as ex


class Export(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle, cls.fitted = ex.build("synthetic")

    def test_eight_candidates_and_pca(self):
        self.assertEqual(len(self.bundle["candidates"]), 8)
        self.assertEqual(self.bundle["pca"]["of"], self.bundle["best"])
        self.assertTrue(self.bundle["simulated"])
        self.assertEqual(len(self.bundle["features"]), 20)

    def test_models_were_scaled_with_the_saved_scaler(self):
        for c in self.bundle["candidates"].values():
            np.testing.assert_allclose(c["mean"], self.bundle["scaler"]["mean"], rtol=1e-9)
            np.testing.assert_allclose(c["sd"], self.bundle["scaler"]["sd"], rtol=1e-9)

    def test_fixture_covers_every_candidate(self):
        f = ex.fixture(self.bundle, self.fitted)
        self.assertEqual(set(f["scores"]), {*self.bundle["candidates"], "pca", "h3"})
        self.assertTrue(all(len(s) == len(f["windows"]) for s in f["scores"].values()))

    def test_signals_give_the_recorded_features(self):
        signals = self.bundle["signals"]
        same = next(t for t in self.bundle["recorded"] if t["phase"] == "pre")
        np.testing.assert_allclose(signals["windows"], same["windows"], rtol=1e-9)
        self.assertEqual(len(signals["current"]), 600)

    def test_h3_and_h4_match_h2(self):
        self.assertEqual(self.bundle["stale"], [])


if __name__ == "__main__":
    unittest.main()
