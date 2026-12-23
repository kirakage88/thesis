"""python -m unittest test_h1"""
import unittest

import numpy as np
import pandas as pd

import h1
from h1 import ALL_FEATURES, FEATURES, SETS


def windows(unit, unit_type, phase, pair_id, value):
    info = dict(unit_id=unit, unit_type=unit_type, visit_id=1, trial_id=f"{unit}/{phase}{pair_id}", phase=phase,
                fault_type="none" if unit_type == "healthy" else "loose_front_panel", pair_id=pair_id)
    return [{**info, "window_index": w, **{f: value for f in ALL_FEATURES}} for w in range(6)]


class H1(unittest.TestCase):
    def setUp(self):
        # healthy values 9 and 11: mean 10, SD over the 12 windows = sqrt(12/11)
        self.healthy = pd.DataFrame(windows("H1", "healthy", "normal", np.nan, 9) +
                                    windows("H2", "healthy", "normal", np.nan, 11))
        rows = []
        for pair_id, pre, post in ((2, 12, 15), (1, 10, 11)):   # out of order on purpose
            rows += windows("INJ-1", "injected", "pre", pair_id, pre)
            rows += windows("INJ-1", "injected", "post", pair_id, post)
        self.injected = pd.DataFrame(rows + windows("INJ-1", "injected", "recovery", np.nan, 99))
        self.sd = np.sqrt(12 / 11)

    def run_steps(self):
        _, z = h1.zscores(self.healthy, self.injected)
        scores = h1.trial_scores(z)
        pairs, _ = h1.pair(scores)
        return scores, pairs

    def test_score_matches_hand_calculation(self):
        scores, _ = self.run_steps()
        row = scores[scores.trial_id == "INJ-1/post2"].iloc[0]
        self.assertAlmostEqual(row.score_thermal, 5 / self.sd)
        self.assertEqual(len(scores), 7)

    def test_pairs_follow_pair_id(self):
        _, pairs = self.run_steps()
        d = h1.h1a_table(pairs).query("group == 'current'").set_index("pair_id").d
        self.assertAlmostEqual(d[1], 1 / self.sd)
        self.assertAlmostEqual(d[2], 3 / self.sd)

    def test_injected_data_does_not_change_the_reference(self):
        before, _ = h1.zscores(self.healthy, self.injected)
        self.injected[ALL_FEATURES] *= 5
        after, _ = h1.zscores(self.healthy, self.injected)
        self.assertTrue(before.equals(after))

    def test_feature_sets(self):
        self.assertEqual((len(SETS["base"]), len(SETS["vib"])), (15, 18))
        self.assertFalse(set(FEATURES["airflow"]) & set(SETS["vib"]))


if __name__ == "__main__":
    unittest.main()
