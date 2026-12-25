"""Checks of the simulated unit, without internet. Run: python test_simulate_live.py"""
import unittest

import simulate_live as sl
from live_dashboard import READINGS

START = 1_800_000_000_000


class Simulated(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sent = {}
        cls.sim = sl.Simulation("S104-1", lambda t, rows: cls.sent.setdefault(t, []).extend(rows), seed=1, now=START / 1000)
        cls.at = START
        cls.run_for(120)
        cls.calm = {t: len(r) for t, r in cls.sent.items()}
        cls.said = cls.sim.command("2")
        cls.run_for(120)
        cls.sim.command("2")
        cls.run_for(120)

    @classmethod
    def run_for(cls, seconds):
        for _ in range(seconds):
            cls.sim.advance(cls.at)
            cls.at += 1000

    def test_everything_is_marked_as_simulated(self):
        for table in ("readings", "windows", "alerts"):
            self.assertTrue(self.sent[table] and all(r["simulated"] is True for r in self.sent[table]), table)

    def test_one_reading_a_second_and_one_window_every_10_s(self):
        self.assertEqual((len(self.sent["readings"]), len(self.sent["windows"]), len(self.sent["scores"])), (360, 36, 144))
        self.assertTrue(all(r[k] is not None for r in self.sent["readings"] for k in READINGS))
        self.assertEqual({s["window_id"] for s in self.sent["scores"]}, {w["id"] for w in self.sent["windows"]})

    def test_normal_at_first_then_an_alert_that_ends(self):
        self.assertNotIn("alerts", self.calm)
        self.assertIn("thermal", self.said)
        self.assertEqual({a["sensor_group"] for a in self.sent["alerts"]}, {"thermal"})
        last = {a["id"]: a for a in self.sent["alerts"]}
        self.assertTrue(all(a["ended_at"] for a in last.values()))

    def test_a_reset_while_it_runs_sends_the_models_again(self):
        class Base:
            there, saved = [{"id": 1}], []
            request = lambda self, method, path: self.there
            save_models = lambda self, *tables: self.saved.append(tables)
        base = Base()
        sl.keep_models(base, ("models", "healthy"))
        self.assertEqual(base.saved, [])
        base.there = []
        sl.keep_models(base, ("models", "healthy"))
        self.assertEqual(base.saved, [("models", "healthy")])

    def test_wrong_input(self):
        self.assertIn("Type", self.sim.command("9"))
        self.assertIn("normal", self.sim.command("0"))


if __name__ == "__main__":
    unittest.main()
