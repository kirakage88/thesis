"""Checks of the demo program, with the synthetic models in experiment/features/synthetic/. Run: python test_demo_server.py"""
import http.client
import http.server
import json
import threading
import unittest

import numpy as np

import demo_server as ds

SCORER = ds.Scorer()


class DemoTest(unittest.TestCase):
    def setUp(self):
        self.demo = ds.Demo(seed=1, now=1_800_000_000, scorer=SCORER)

    def main_scores(self):
        return self.demo.trace[-1][0]

    def test_every_unit_is_normal_at_first(self):
        self.assertEqual(len(self.demo.trace), ds.TRACE_S)
        self.assertLess(max(a.max() for a, _ in self.demo.trace), 1)
        self.assertEqual(self.demo.alerts, [])
        self.assertAlmostEqual(self.demo.now, 1_800_000_000)

    def test_each_group_raises_the_score_of_its_unit_only_and_recovers(self):
        for g, group in enumerate(ds.GROUPS):
            with self.subTest(group):
                self.demo.reset()
                self.demo.disturb("E103-2", group, True)
                self.demo.advance(10)
                self.assertLess(self.main_scores().max(), 1)  # six windows are needed: no alert at once
                self.demo.advance(50)
                i = ds.UNITS.index("E103-2")
                models = slice(0, 3) if group == "airflow" else slice(0, 4)
                self.assertTrue((self.main_scores()[i, models] > 1).all())
                self.assertLess(np.delete(self.main_scores(), i, axis=0).max(), 1)
                self.assertEqual(self.demo.distance()[i].argmax(), g)
                self.assertEqual({a["group"] for a in self.demo.alerts if a["model"] < 3}, {group})
                self.demo.disturb("E103-2", group, False)
                self.demo.advance(70)
                self.assertLess(self.main_scores().max(), 1)
                self.assertTrue(all(a["end"] and a["end"] > a["start"] for a in self.demo.alerts))

    def test_features_stay_possible(self):
        for group in ds.GROUPS:
            self.demo.disturb("S104-1", group, True)
        self.demo.advance(60)
        x = np.mean(self.demo.windows, axis=0)
        np.testing.assert_allclose(x[:, ds.COL["delta_t_mean"]], x[:, ds.COL["inlet_temp_mean"]] - x[:, ds.COL["outlet_temp_mean"]])
        self.assertTrue((x[:, ds.AT_LEAST_0] >= 0).all())

    def test_the_limit_is_the_one_saved_by_h2(self):
        score, (module, inputs, model, low, limit) = SCORER, SCORER.parts[1]
        x = self.demo.windows[-1]
        np.testing.assert_allclose(score(x)[:, 1] * (limit - low) + low, module.score(model, inputs(x)))

    def test_reset_makes_everything_normal_at_once(self):
        self.demo.disturb("S104-1", "thermal", True)
        self.demo.advance(60)
        self.assertTrue(self.demo.alerts)
        self.demo.reset()
        self.assertLess(self.main_scores().max(), 1)
        self.assertEqual(self.demo.alerts, [])
        self.assertEqual(sum(self.demo.tick()["units"]["S104-1"]["on"]), 0)

    def test_the_messages_are_small_and_complete(self):
        tick, hello = self.demo.tick(), self.demo.hello()
        self.assertLess(len(json.dumps(tick)), 8000)
        self.assertEqual(list(tick["units"]), ds.UNITS)
        self.assertEqual([len(tick["units"]["S104-1"][k]) for k in "swdrf"], [4, 4, 5, 8, 14])
        before = hello["before"]["S104-1"]
        self.assertEqual([len(before[k]) for k in ("f", "s", "main", "raw", "r")], [ds.PAST, ds.PAST, ds.TRACE_S, ds.TRACE_S, 60])
        self.assertTrue(np.isfinite([v for u in hello["before"].values() for row in u["r"] for v in row]).all())


class WebTest(unittest.TestCase):
    def setUp(self):
        self.demo = ds.Demo(seed=1, scorer=SCORER)
        self.server = ds.DemoServer(self.demo, port=0)
        self.server.hosts = {f"127.0.0.1:{self.server.server_port}"}
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.home = f"127.0.0.1:{self.server.server_port}"

    def post(self, path, body, **headers):
        link = http.client.HTTPConnection(self.home, timeout=10)
        headers = {"Origin": f"http://{self.home}", "Content-Type": "application/json", **headers}
        link.request("POST", path, json.dumps(body), {k: v for k, v in headers.items() if v})
        reply = link.getresponse()
        data = reply.read()
        link.close()
        return reply.status, json.loads(data)

    def test_controls(self):
        self.assertEqual(self.post("/api/demo/disturb", {"unit": "S104-1", "group": "thermal", "on": True})[0], 200)
        self.assertTrue(self.demo.on[0, 1])
        self.assertEqual(self.post("/api/demo/reset", {})[0], 200)
        self.assertFalse(self.demo.on.any())

    @unittest.skipUnless((ds.DIST / "demo" / "index.html").exists(), "the pages are not built")
    def test_a_second_start_finds_the_first(self):
        self.assertTrue(ds.running(self.server.server_port))
        with http.server.HTTPServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler) as other:
            threading.Thread(target=other.handle_request, daemon=True).start()
            self.assertFalse(ds.running(other.server_port))

    def test_refused(self):
        good = {"unit": "S104-1", "group": "thermal", "on": True}
        self.assertEqual(self.post("/api/demo/disturb", {**good, "unit": "X"})[0], 409)
        self.assertEqual(self.post("/api/demo/disturb", {**good, "on": 1})[0], 409)
        self.assertEqual(self.post("/api/demo/disturb", good, Origin="http://example.com")[0], 403)
        self.assertEqual(self.post("/api/demo/disturb", good, Origin=None)[0], 403)
        self.assertEqual(self.post("/api/trials", {})[0], 404)
        self.assertFalse(self.demo.on.any())

    def test_events(self):
        link = http.client.HTTPConnection(self.home, timeout=10)
        self.addCleanup(link.close)
        link.request("GET", "/api/demo/events")
        reply = link.getresponse()

        def message():
            kind, data, _ = (reply.readline().decode().strip() for _ in range(3))
            return kind.removeprefix("event: "), json.loads(data.removeprefix("data: "))

        kind, hello = message()
        self.assertEqual((kind, len(hello["models"])), ("hello", 4))
        self.demo.advance()
        self.assertEqual(message()[0], "tick")
        self.demo.reset()
        self.assertEqual(message()[0], "hello")  # the old scores are gone, so the pages start again


if __name__ == "__main__":
    unittest.main()
