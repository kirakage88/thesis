"""Checks of the live program without hardware or internet. Run: python test_live_dashboard.py"""
import http.server
import json
import sys
import threading
import unittest
from pathlib import Path

import numpy as np

import live_dashboard as ld
from extract_features import REPO, trial_rows
from fake_receiver import FakeReceiver, StepClock
from live_dashboard import FEATURES, GROUPS, tl

CFG = ld.load_config(ld.HERE.parent / "features" / "calibration.json")
START = 1_800_000_000_000
SYNTHETIC = REPO / "experiment" / "features" / "synthetic"


def recorded(folder):
    """The packets and current rows of a saved trial, as they came from the nodes."""
    rec = ld.Recording(1, START, CFG, ld.CurrentNode(lambda a, b: []))
    probes = tl.read_probes(folder)
    for node, name in ((1, "ambient"), (3, "vibration"), (4, "airflow")):
        raw, per, rate = tl.read_raw(folder, node), tl.PER_PACKET[node], tl.NODES[node][1]
        for seq in range(60 * rate // per):
            t = (seq + 1) * per * 1000 / rate
            before = [p for p in probes if p[0] < t]
            rec.add({"node": node, "trial": 1, "seq": seq, "rssi": -60, "t_first": seq * per * 1000 // rate,
                     "samples": [tuple(raw[seq * per + i][1]) for i in range(per)],
                     "probes": (*before[-1][1:], before[-1][0]) if node == 1 and before else None})
    amps = tl.read_raw(folder, 2)
    rec.current.streams[1] = {i: (START + i * 100 + 40, amps[i][1][0]) for i in amps}
    return rec


class Setup:
    """The live program with the pretend receiver, on a clock that only moves when someone waits."""

    def __init__(self, scores=None, nodes=(1, 2, 3, 4), **trouble):
        self.clock, self.sent = StepClock(), {}
        self.receiver = FakeReceiver(self.clock)
        for name, value in trouble.items():
            setattr(self.receiver, name, value)
        self.now_ms = lambda: START + self.clock.now() * 1000
        self.current = ld.CurrentNode(self.receiver.rows)
        self.live = ld.Live("S106-1", self.receiver, lambda t, rows: self.sent.setdefault(t, []).extend(rows), CFG, scores,
                            self.current, nodes, self.clock.now, self.now_ms)

    def run(self, seconds):
        end, polled = self.clock.now() + seconds, None
        while self.clock.now() < end:
            if polled is None or self.clock.now() - polled >= 1:
                polled = self.clock.now()
                self.current.poll(self.now_ms())
            self.live.step()
        return self


class Features(unittest.TestCase):
    def test_same_features_as_the_study(self):
        used = 0
        for folder in sorted((REPO / "experiment" / "data" / "INJ-1").glob("trial_*")):
            try:
                want = trial_rows(folder, CFG)
            except ld.Skip:
                continue
            rec = recorded(folder)
            for w in range(6):
                got = rec.features(w)
                np.testing.assert_allclose([got[f] for f in FEATURES], [want[w][f] for f in FEATURES], rtol=1e-6, atol=1e-6, err_msg=folder.name)
            used += 1
            if used == 12:
                break
        self.assertGreater(used, 0)

    def test_a_lost_packet_empties_only_its_sensor_and_window(self):
        folder = next(p for p in sorted((REPO / "experiment" / "data" / "INJ-1").glob("trial_*")))
        rec = recorded(folder)
        del rec.packets[3, 5]
        first, second = rec.features(0), rec.features(1)
        self.assertEqual([g for g, part in GROUPS.items() if any(np.isnan(first[f]) for f in FEATURES[part])], ["vibration"])
        self.assertFalse(any(np.isnan(v) for v in second.values()))


class Stream(unittest.TestCase):
    def test_readings_every_second_and_windows_every_10_s(self):
        sent = Setup().run(200).sent
        self.assertGreaterEqual(len(sent["readings"]), 190)
        times = [r["measured_at"] for r in sent["readings"]]
        self.assertEqual(times, sorted(set(times)))
        self.assertTrue(all(v is not None for r in sent["readings"] for v in r.values()))
        self.assertGreaterEqual(len(sent["windows"]), 18)
        self.assertTrue(all(v is not None for r in sent["windows"] for v in r.values()))
        self.assertEqual(set(sent["readings"][0]), {"unit_id", "measured_at", *ld.READINGS})
        self.assertNotIn("scores", sent)

    def test_a_missing_node_leaves_the_others(self):
        sent = Setup(silent={3}, current_off=True).run(100).sent
        self.assertGreaterEqual(len(sent["readings"]), 90)
        for r in sent["readings"]:
            self.assertEqual([k for k in ld.READINGS if r[k] is None], ["current_amps", "vibration"])
        self.assertTrue(all(w["vib_rms"] is None and w["current_mean"] is None and w["airflow_mean"] is not None for w in sent["windows"]))

    def test_nothing_is_sent_when_no_node_answers(self):
        self.assertEqual(Setup(silent={1, 3, 4}, current_off=True).run(70).sent, {})

    def test_after_the_cable_was_out(self):
        s = Setup()
        s.run(20)
        s.receiver.unplug()
        with self.assertRaises(OSError):
            s.live.step()
        s.receiver.plug()
        s.live.began = None
        before = len(s.sent["readings"])
        s.run(30)
        self.assertGreaterEqual(len(s.sent["readings"]) - before, 25)


class Models(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from demo_server import Scorer
        cls.scorer = Scorer(SYNTHETIC)  # only to check the program; it refuses these models for a real unit

    def windows(self, scores, n, shift=0, at=0):
        """n healthy windows with some features moved by `shift` SD."""
        rows, alerts = [], []
        for i in range(n):
            x = self.scorer.mean + shift * self.scorer.sd * [f.startswith(("outlet", "coil")) for f in FEATURES]
            r, a = scores.add(START + (at + i) * 10_000, f"w{at + i}", dict(zip(FEATURES, x)))
            rows += r
            alerts += [dict(x) for x in a]
        return rows, alerts

    def test_a_score_needs_six_windows_close_together(self):
        scores = ld.Scores(self.scorer, "S106-1")
        rows, _ = self.windows(scores, 6)
        self.assertEqual([r["minute_score"] is None for r in rows], [True] * 20 + [False] * 4)
        rows, _ = self.windows(scores, 1, at=20)
        self.assertTrue(all(r["minute_score"] is None for r in rows))

    def test_an_alert_opens_once_and_ends(self):
        scores = ld.Scores(self.scorer, "S106-1")
        self.windows(scores, 6)
        _, up = self.windows(scores, 6, shift=8, at=6)
        self.assertEqual({a["sensor_group"] for a in up}, {"thermal"})
        self.assertEqual(len({a["id"] for a in up}), len({a["model_id"] for a in up}))
        self.assertTrue(all(a["ended_at"] is None for a in up))
        _, down = self.windows(scores, 6, at=12)
        self.assertEqual({a["id"] for a in down if a["ended_at"]}, {a["id"] for a in up})
        self.assertEqual(set(down[0]), {"id", "unit_id", "model_id", "sensor_group", "started_at", "ended_at", "highest_score"})

    def test_an_alert_ends_when_the_scores_stop(self):
        scores = ld.Scores(self.scorer, "S106-1")
        _, up = self.windows(scores, 8, shift=8)
        empty = dict.fromkeys(FEATURES, np.nan)
        self.assertEqual(scores.add(START + 100_000, "x", empty), ([], []))
        _, ended = scores.add(START + 200_000, "y", empty)
        self.assertEqual({a["id"] for a in ended}, {a["id"] for a in up})
        self.assertEqual(ended[0]["ended_at"], ld.iso(START + 80_000))
        self.assertEqual(scores.add(START + 210_000, "z", empty), ([], []))

    def test_scores_go_out_with_the_windows(self):
        sent = Setup(ld.Scores(self.scorer, "S106-1")).run(130).sent
        self.assertEqual({r["window_id"] for r in sent["scores"]}, {w["id"] for w in sent["windows"]})
        self.assertEqual({r["model_id"] for r in sent["scores"]}, {1, 2, 3, 4})

    def test_synthetic_models_are_refused(self):
        with self.assertRaises(SystemExit):
            ld.Scores.load(SYNTHETIC)

    def test_tables(self):
        models, healthy = ld.Scores.tables(self.scorer, SYNTHETIC)
        self.assertEqual([m["id"] for m in models], [1, 2, 3, 4])
        self.assertTrue(all(m["lowest_healthy"] < m["alert_limit"] for m in models))
        self.assertTrue(all(h["usual_low"] <= h["usual_high"] and h["healthy_sd"] > 0 for h in healthy))
        json.dumps([models, healthy], allow_nan=False)


class Internet(unittest.TestCase):
    """The writer against a small web server instead of Supabase."""

    def setUp(self):
        self.got, self.codes = got, codes = [], []

        class Answer(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                code = codes.pop(0) if codes else 201
                if code == 201:
                    got.append((self.path, self.headers["apikey"], body))
                self.send_response(code)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *_):
                pass
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Answer)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = ld.Supabase(f"http://127.0.0.1:{self.server.server_port}", "sb_secret_test")

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def test_rows_go_in_order_and_together(self):
        self.base.put("windows", [{"id": 1}])
        self.base.put("scores", [{"window_id": 1, "model_id": m} for m in (1, 2)])
        while self.base.send_next():
            pass
        self.assertEqual([(p, len(b)) for p, _, b in self.got],
                         [("/rest/v1/windows?on_conflict=unit_id,started_at", 1), ("/rest/v1/scores?on_conflict=window_id,model_id", 2)])
        self.assertEqual(self.got[0][1], "sb_secret_test")

    def test_rows_wait_while_there_is_no_internet(self):
        self.codes[:] = [503]
        self.base.start()
        self.base.put("readings", [{"a": 1}])
        self.base.stop()
        self.assertEqual(len(self.base.rows), 1)  # still here, not lost
        self.base.stopping = False
        self.base.send_next()
        self.assertEqual(len(self.got), 1)

    def test_rows_that_are_refused_do_not_block_the_rest(self):
        self.codes[:] = [400]
        self.base.put("alerts", [{"id": 1}])
        self.base.put("readings", [{"a": 1}])
        self.base.start()
        self.base.stop()
        self.assertEqual([p for p, _, _ in self.got], ["/rest/v1/readings?on_conflict=unit_id,measured_at"])

    def test_the_same_alert_twice_is_sent_once(self):
        self.base.put("alerts", [{"id": 1, "highest_score": 1}, {"id": 1, "highest_score": 2}])
        self.base.send_next()
        self.assertEqual(self.got[0][2], [{"id": 1, "highest_score": 2}])

    def test_the_wrong_key_is_refused(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "s.json"
            path.write_text('{"url": "https://x.supabase.co", "secret_key": "sb_publishable_x"}')
            with self.assertRaises(SystemExit):
                ld.Supabase.from_file(path)
            with self.assertRaises(SystemExit):
                ld.Supabase.from_file(Path(d) / "none.json")


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    unittest.main()
