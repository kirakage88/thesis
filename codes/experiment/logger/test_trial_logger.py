"""Checks of the trial logger with a pretend receiver. Run: python test_trial_logger.py

Everything is saved in temporary folders. No hardware, internet or Supabase is used.
"""
import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import trial_logger as tl
from fake_receiver import FakeReceiver, StepClock, replacements

SETUP = {"unit_id": "TEST-1", "session_id": "20270104_080000", "unit_type": "healthy", "visit_id": "1",
         "phase": "normal", "fault_type": "none"}


class LoggerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.unit = Path(tmp.name) / "TEST-1"
        self.unit.mkdir()
        self.clock = StepClock()
        self.port = FakeReceiver(self.clock)
        patch = mock.patch.multiple(tl, **replacements(self.clock))
        patch.start()
        self.addCleanup(patch.stop)
        self.args = SimpleNamespace(out=str(self.unit), nodes=[1, 2, 3, 4], t4a=False, tail=5, current_wait=90)
        self.printed = io.StringIO()
        self.told = []

    def heard(self, kind, **info):
        self.told.append((kind, info))

    def record(self, **options):
        with contextlib.redirect_stdout(self.printed):
            folder, ok, _ = tl.run_trial(self.port, self.args, dict(SETUP), fetch=self.port.rows,
                                         **{"abort": lambda: False, "on_progress": self.heard, **options})
        return folder, ok, json.loads((folder / "metadata.json").read_text())

    def rows_in(self, folder, name):
        with open(folder / f"{name}.csv", newline="") as f:
            return len(list(csv.DictReader(f)))


class Trial(LoggerTest):
    def test_complete(self):
        folder, ok, meta = self.record()
        self.assertTrue(ok and meta["complete"])
        self.assertEqual(folder.parent, self.unit)
        want = {"ambient": 600, "current": 600, "vibration": 6000, "airflow": 600, "probes": 60, "line": 600}
        self.assertEqual({name: self.rows_in(folder, name) for name in want}, want)
        self.assertEqual((meta["missing_nodes"], meta["sensor_problems"]), ([], []))

    def test_progress(self):
        self.record()
        recording = [info for kind, info in self.told if kind == "recording"]
        self.assertEqual(recording[0], {"elapsed": 0, "packets": {1: 0, 2: 0, 3: 0, 4: 0}})
        self.assertEqual(recording[-1]["packets"], {1: 60, 2: 0, 3: 240, 4: 60})
        self.assertGreater(recording[-1]["elapsed"], 64)
        self.assertEqual(self.told[-1], ("current", {"samples": 600}))

    def test_abort(self):
        folder, ok, meta = self.record(abort=lambda: self.clock.now() > 20)
        self.assertFalse(ok)
        self.assertEqual((folder.parent.name, meta["invalid_reason"].split(";")[0]), (tl.INVALID, "aborted by the researcher"))
        self.assertIn("aborted", [kind for kind, _ in self.told])

    def test_keyboard_is_the_default_abort(self):
        with mock.patch("msvcrt.kbhit", side_effect=[False] * 50 + [True, False]), mock.patch("msvcrt.getwch", return_value="a"), \
                contextlib.redirect_stdout(self.printed):
            _, ok, meta = tl.run_trial(self.port, self.args, dict(SETUP), fetch=self.port.rows)
        self.assertTrue(meta["aborted"] and not ok)

    def test_unplugged(self):
        self.port.unplug_after = 30
        folder, ok, meta = self.record()
        self.assertFalse(ok)
        self.assertTrue(meta["receiver_lost"])
        self.assertEqual(folder.parent.name, tl.INVALID)
        self.assertGreater(self.rows_in(folder, "ambient"), 250)
        self.assertIn("lost", [kind for kind, _ in self.told])

    def test_silent_node_and_lost_packet(self):
        self.port.silent = {4}
        self.port.dropped = {3: {10}}
        _, ok, meta = self.record()
        self.assertFalse(ok)
        self.assertEqual(meta["missing_nodes"], [3, 4])
        self.assertIn("node 3 5975/6000 samples", meta["invalid_reason"])

    def test_broken_sensors(self):
        self.port.dead_probe, self.port.frozen_vibration = "B", True
        _, ok, meta = self.record()
        self.assertFalse(ok)
        self.assertEqual(len([p for p in meta["sensor_problems"] if "probe B" in p or "frozen" in p]), 2)

    def test_late_current_rows(self):
        self.port.late_fetches = 3
        _, ok, _ = self.record()
        self.assertTrue(ok)
        samples = [info["samples"] for kind, info in self.told if kind == "current"]
        self.assertEqual((len(samples), samples[-1]), (4, 600))


class Refetch(LoggerTest):
    def refetch(self, folder):
        with contextlib.redirect_stdout(self.printed):
            folder = tl.refetch(folder, self.args, fetch=self.port.rows, on_progress=self.heard)
        return folder, json.loads((folder / "metadata.json").read_text())

    def late(self):
        self.port.late_fetches = 1000  # Supabase never catches up during the trial
        folder, ok, _ = self.record()
        self.assertFalse(ok)
        self.port.late_fetches = 0
        return folder

    def test_makes_the_trial_complete(self):
        folder, meta = self.refetch(self.late())
        self.assertTrue(meta["complete"] and not meta["invalid"])
        self.assertEqual(folder.parent, self.unit)

    def test_does_not_repair_a_dead_sensor(self):
        self.port.dead_probe = "A"
        folder, meta = self.refetch(self.late())
        self.assertEqual((meta["complete"], folder.parent.name), (False, tl.INVALID))
        self.assertEqual(self.rows_in(folder, "current"), 600)  # the current rows are still added

    def test_does_not_accept_an_aborted_trial(self):
        self.port.late_fetches = 1000
        folder, _, _ = self.record(abort=lambda: self.clock.now() > 62)  # all packets are in, then Stop
        self.port.late_fetches = 0
        folder, meta = self.refetch(folder)
        self.assertEqual((meta["complete"], folder.parent.name), (False, tl.INVALID))


class Check(LoggerTest):
    def check(self, last=None):
        results = []
        with contextlib.redirect_stdout(self.printed):
            ok = tl.check_connections(self.port, self.args.nodes, fetch=self.port.latest_row, last=last,
                                      fetch_window=self.port.rows, on_result=results.append)
        return ok, {r["node"]: r for r in results}

    def test_all_connected(self):
        ok, nodes = self.check()
        self.assertTrue(ok)
        self.assertEqual({n: r["verdict"] for n, r in nodes.items()}, {1: "OK", 2: "OK", 3: "OK", 4: "OK"})
        self.assertAlmostEqual(nodes[1]["live"][0], 24, delta=1)
        self.assertEqual(len(nodes[2]["live"]), 1)

    def test_says_why_the_last_trial_failed(self):
        self.port.silent = {4}
        _, _, meta = self.record()
        ok, nodes = self.check(last=meta)
        self.assertFalse(ok)
        self.assertEqual(nodes[4]["verdict"], "NO REPLY")
        self.assertIn("no answer", nodes[4]["reason"])
        self.assertIsNone(nodes[1]["reason"])

    def test_no_current_rows(self):
        self.port.current_off = True
        ok, nodes = self.check()
        self.assertEqual((ok, nodes[2]["verdict"]), (False, "NO DATA"))


if __name__ == "__main__":
    unittest.main()
