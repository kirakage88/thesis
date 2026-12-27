"""Checks of the logger's web server with a pretend receiver. Run: python test_logger_server.py

Trials run 50 times faster and are saved in temporary folders. No hardware, internet or Supabase is used.
"""
import _thread
import contextlib
import http.client
import io
import json
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import logger_server as ls
import trial_editor as te
import trial_logger as tl
from fake_receiver import Clock, FakeReceiver, StepClock, replacements


TEST_UNIT = {**dict.fromkeys(tl.META_FIELDS, ""), "unit_id": "TEST-1", "unit_type": "healthy", "visit_id": "1",
             "phase": "normal", "fault_type": "none"}


class ServerTest(unittest.TestCase):
    SPEED = 50
    SETUP = TEST_UNIT  # None: the page has not chosen a unit yet

    def setUp(self):
        self.printed = io.StringIO()
        quiet = contextlib.redirect_stdout(self.printed)
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        patch = mock.patch.multiple(tl, **replacements(Clock()))  # simulation() replaces these; put back afterwards
        patch.start()
        self.addCleanup(patch.stop)
        self.dist = self.tmp / "dist"
        (self.dist / "logger").mkdir(parents=True)
        (self.dist / "logger" / "index.html").write_text("<p>page</p>")
        (self.dist / "a.js").write_text("1")
        (self.dist / "a.woff2").write_bytes(b"1")
        (self.tmp / "secret.json").write_text("{}")
        self.data = self.tmp / "data"
        self.data.mkdir()
        self.recorder = ls.simulation(self.data, self.SPEED)
        self.recorder.settle_s = 0
        self.addCleanup(self.recorder.close)
        self.unit = self.data / "TEST-1"
        if self.SETUP:
            self.recorder.save_setup(self.SETUP)
        self.server = ls.Server(self.recorder, web_port=0, dist=self.dist)
        self.home = f"127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(self.close)

    def close(self):
        self.server.shutdown()
        self.recorder.close()
        self.server.server_close()

    def ask(self, method, path, body="{}", **headers):
        link = http.client.HTTPConnection(self.home, timeout=10)
        if method == "POST":
            headers = {"Origin": f"http://{self.home}", "Content-Type": "application/json", **headers}
        link.request(method, path, body if method == "POST" else None, {k.replace("_", "-"): v for k, v in headers.items() if v})
        reply = link.getresponse()
        data = reply.read()
        link.close()
        return reply, data

    def post(self, path, **kw):
        reply, data = self.ask("POST", path, **kw)
        return reply.status, json.loads(data)

    def state(self):
        return json.loads(self.ask("GET", "/api/state")[1])

    def until(self, *stages, seconds=10):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            state = self.state()
            if state["stage"] in stages:
                return state
            time.sleep(0.02)
        self.fail(f"still {state['stage']}, expected {stages}")

    def listen(self):
        """Opens the live updates, as the page does. Returns (connection, a function that reads the next state)."""
        link = http.client.HTTPConnection(self.home, timeout=10)
        link.request("GET", "/api/events")
        reply = link.getresponse()

        def next_state():
            while True:
                line = reply.readline().decode()
                if not line:
                    raise EOFError
                if line.startswith("data: {"):
                    return json.loads(line[6:])
        return reply, next_state


class Trials(ServerTest):
    def test_complete_trial(self):
        self.assertEqual((self.state()["stage"], self.state()["saved"]), ("ready", 0))
        self.assertEqual(self.post("/api/trials"), (200, {}))
        state = self.until("recording")
        self.assertEqual(state["nodes"][1], {"id": 2, "state": "waiting"})
        self.assertEqual(state["nodes"][2]["want"], 240)
        state = self.until("saved", "incomplete")
        self.assertEqual((state["stage"], state["saved"], state["planned"]), ("saved", 1, 20), state["problems"])
        self.assertEqual({n["state"] for n in state["nodes"]}, {"connected"})
        self.assertEqual(len(list(self.unit.glob("trial_*"))), 1)

    def test_stop(self):
        self.assertEqual(self.post("/api/abort")[0], 409)
        self.post("/api/trials")
        self.until("recording")
        self.assertEqual(self.post("/api/abort")[0], 200)
        state = self.until("stopped")
        self.assertEqual((state["saved"], state["invalid"]), (0, 1))
        self.assertEqual(len(list((self.unit / tl.INVALID).glob("trial_*"))), 1)

    def test_second_start_is_refused(self):
        self.post("/api/trials")
        status, reply = self.post("/api/trials")
        self.assertEqual(status, 409)
        self.assertIn("busy", reply["error"])
        self.until("saved")
        self.assertEqual(self.state()["saved"], 1)

    def test_many_starts_at_once_give_one_trial(self):
        replies = []
        clicks = [threading.Thread(target=lambda: replies.append(self.post("/api/trials")[0])) for _ in range(8)]
        [c.start() for c in clicks]
        [c.join() for c in clicks]
        self.assertEqual(sorted(replies), [200] + [409] * 7)
        self.until("saved")

    def test_closing_the_page_does_not_stop_the_trial(self):
        first, next_state = self.listen()
        next_state()
        self.post("/api/trials")
        while next_state()["stage"] != "recording":
            pass
        first.close()
        second, next_state = self.listen()  # the page is opened again, in two tabs
        third, other_state = self.listen()
        self.assertEqual(next_state()["stage"], "recording")
        self.assertEqual(other_state()["stage"], "recording")
        for read in (next_state, other_state):
            while (state := read())["stage"] in ("recording", "finishing"):
                pass
            self.assertEqual((state["stage"], state["saved"]), ("saved", 1))
        second.close(), third.close()

    def test_silent_node_is_seen_during_the_trial(self):
        self.recorder.port.silent = {4}
        self.post("/api/trials")
        seen, state = False, self.until("recording")
        while state["stage"] == "recording":
            seen |= state["nodes"][3]["state"] == "silent"
            self.assertNotEqual(state["nodes"][0]["state"], "silent")
            state = self.state()
        self.assertTrue(seen)
        state = self.until("incomplete")
        self.assertEqual([n["state"] for n in state["nodes"]], ["connected", "connected", "connected", "missing"])
        self.assertIn("Airflow: 0 of 600 samples.", state["problems"])
        self.assertIn("Moved to INVALID. Record it again.", state["problems"])

    def test_waits_for_current_data(self):
        self.recorder.port.late_fetches = 3
        self.recorder.fetch = lambda a, b: (time.sleep(0.1), self.recorder.port.rows(a, b))[1]
        self.post("/api/trials")
        state = self.until("finishing")
        while state["stage"] == "finishing" and state["nodes"][1].get("got") is None:
            state = self.state()
        self.assertEqual((state["stage"], state["nodes"][1]["want"]), ("finishing", 600))
        self.assertEqual(self.post("/api/abort")[0], 409)
        self.assertEqual(self.until("saved", "incomplete")["stage"], "saved")

    def test_visit_complete(self):
        with mock.patch.object(tl, "TRIALS_PER_VISIT", 1):
            self.recorder.update(**self.recorder.summary())
            self.post("/api/trials")
            self.until("complete")
            self.assertEqual(self.post("/api/trials")[0], 409)

    def test_means_after_every_trial(self):
        self.post("/api/trials")
        state = self.until("saved", "incomplete")
        self.assertEqual(sorted(state["means"]), ["1", "2", "3", "4"])
        self.assertTrue(state["means"]["4"].endswith(" m/s"), state["means"])

    def test_means_leave_out_invalid_readings(self):
        folder = self.tmp / "trial_x"
        folder.mkdir()
        tl.write_raw(folder, 2, {0: (0, [2.0], -50), 1: (100, [float("nan")], -50), 2: (200, [4.0], -50)})
        tl.write_raw(folder, 1, {0: (0, [20.0, 50.0], -50), 1: (100, [22.0, 60.0], -50)})
        tl.write_probes(folder, [(0, 10.0, float("nan"), 30.0), (1000, 12.0, float("nan"), 30.0)])
        self.assertEqual(ls.trial_means(folder, [1, 2, 4]),
                         {1: "21.0 °C  55 %  A 11.0  B bad  C 30.0", 2: "3.00 A"})

    def test_a_problem_does_not_end_the_program(self):
        with mock.patch.object(tl, "run_trial", side_effect=OSError("disk full")), contextlib.redirect_stderr(io.StringIO()):
            self.post("/api/trials")
            state = self.until("ready")
        self.assertIn("disk full", state["message"])
        self.post("/api/trials")
        self.until("saved")

    def test_ctrl_c_saves_the_running_trial(self):
        def start_then_press(server):  # called when the page would open, so the program is inside run()
            def press():
                self.recorder.start_trial()
                while self.recorder.state["stage"] != "recording":
                    time.sleep(0.01)
                _thread.interrupt_main()
            threading.Thread(target=press).start()
        with mock.patch.object(ls.webbrowser, "open", start_then_press):
            ls.run(self.recorder, web_port=0)  # returns after Ctrl+C
        self.assertFalse(self.recorder.worker.is_alive())
        saved, = (self.unit / tl.INVALID).glob("trial_*/metadata.json")
        self.assertTrue(json.loads(saved.read_text())["aborted"])


class SameFiles(ServerTest):
    def test_as_the_terminal(self):
        """The same pretend data through the terminal's function and through the server gives the same files."""
        def one(name, run):
            clock = StepClock()
            unit = self.tmp / name
            unit.mkdir()
            args = SimpleNamespace(base_out=str(unit), out=str(unit), nodes=[1, 2, 3, 4], t4a=False, tail=5, current_wait=90)
            fixed = SimpleNamespace(time=lambda: 1_799_020_800 + clock.t)
            with mock.patch.multiple(tl, **replacements(clock)), mock.patch.object(tl, "time", fixed):
                run(FakeReceiver(clock), args)
            folder, = unit.glob("trial_*")
            return {f.name: f.read_bytes() for f in folder.iterdir()}

        def terminal(port, args):
            with mock.patch.object(tl, "abort_key_pressed", lambda: False):
                tl.run_trial(port, args, dict(self.recorder.meta), fetch=port.rows)

        def server(port, args):
            recorder = ls.Recorder(port, args, "simulation", port.rows, port.latest_row)
            recorder.meta = dict(self.recorder.meta)
            recorder.state = {**recorder.state, "planned": 20}
            recorder.start_trial()
            recorder.jobs.put(None)  # ends the worker after the trial
            recorder.worker.join()

        with mock.patch.multiple(tl, **{k: getattr(tl, k) for k in ("collect", "wait_for_current", "check_node_link")}):
            a, b = one("terminal", terminal), one("server", server)
        self.assertEqual(sorted(a), ["airflow.csv", "ambient.csv", "current.csv", "line.csv", "metadata.json", "probes.csv", "vibration.csv"])
        self.assertEqual(a, b)


def answers(**change):
    return {**TEST_UNIT, **change}


INJECTED = answers(unit_id="INJ-9", unit_type="injected", phase="pre", fault_type="loose_front_panel",
                   location="home", setpoint_meta="20", room_air_speed="0.1", room_air_speed_method="constant")


class Setup(ServerTest):
    SETUP = None

    def save(self, form):
        status, reply = self.post("/api/setup", body=json.dumps(form))
        return status, reply.get("error")

    def options(self, unit):
        reply, data = self.ask("GET", f"/api/setup?unit={unit}")
        return reply.status, json.loads(data)

    def test_before_a_unit_is_chosen(self):
        state = self.state()
        self.assertEqual((state["stage"], state["setup"]), ("setup", None))
        self.assertEqual(self.post("/api/trials"), (409, {"error": "Choose a unit first."}))
        self.assertEqual(json.loads(self.ask("GET", "/api/units")[1]), {"units": []})

    def test_new_unit(self):
        status, options = self.options("AC-07")
        self.assertEqual((status, options["sessions"]), (200, []))
        self.assertEqual((options["fresh"]["visit_id"], options["fresh"]["phase"], options["fresh"]["fault_type"]), ("1", "normal", "none"))
        self.assertFalse((self.data / "AC-07").exists())  # looking does not create it
        self.assertEqual(self.save(options["fresh"]), (200, None))
        self.assertTrue((self.data / "AC-07").is_dir())
        self.assertEqual((self.state()["stage"], self.state()["setup"]["unit_id"]), ("ready", "AC-07"))
        self.assertEqual(self.options("INJ-1")[1]["fresh"]["phase"], "")

    def test_earlier_visits(self):
        self.save(answers(unit_id="AC-07", location="SBM", setpoint_meta="20"))
        self.post("/api/trials")
        self.until("saved")
        _, options = self.options("ac-07")
        self.assertEqual(options["unit"], "AC-07")
        self.assertEqual([(x["visit"], x["phase"], x["valid"], x["invalid"]) for x in options["sessions"]], [("1", "normal", 1, 0)])
        saved = options["sessions"][0]["values"]
        self.assertEqual((saved["visit_id"], saved["setpoint_meta"]), ("1", "20"))
        fresh = options["fresh"]
        self.assertEqual((fresh["visit_id"], fresh["location"], fresh["unit_type"], fresh["setpoint_meta"]), ("2", "SBM", "healthy", ""))
        self.assertEqual(self.save(saved), (200, None))
        self.assertEqual(self.state()["saved"], 1)
        self.save(fresh)
        self.assertEqual(self.state()["saved"], 0)

    def test_any_earlier_visit_can_be_picked(self):
        unit = self.data / "INJ-9"
        old = [("080000", "1", "pre", "loose_front_panel", True), ("090000", "2", "pre", "reduced_fan_speed", True),
               ("100000", "2", "post", "reduced_fan_speed", False), ("110000", "3", "pre", "blocked_return_air", True)]
        for when, visit, phase, fault, complete in old:
            folder = unit / ("" if complete else tl.INVALID) / f"trial_20270101_{when}"
            folder.mkdir(parents=True)
            (folder / "metadata.json").write_text(json.dumps(answers(
                unit_id="INJ-9", unit_type="injected", visit_id=visit, phase=phase, fault_type=fault, complete=complete)))
        _, options = self.options("INJ-9")
        self.assertEqual([(x["visit"], x["phase"], x["valid"], x["invalid"]) for x in options["sessions"]],
                         [("3", "pre", 1, 0), ("2", "post", 0, 1), ("2", "pre", 1, 0), ("1", "pre", 1, 0)])
        self.assertEqual(options["fresh"]["visit_id"], "4")
        for session in options["sessions"]:
            self.assertEqual(self.save(session["values"]), (200, None))
            state = self.state()
            self.assertEqual((state["setup"]["visit_id"], state["saved"], state["invalid"]),
                             (session["visit"], session["valid"], session["invalid"]))

    def test_as_the_terminal_asks(self):
        """The same answers give the same metadata, key for key."""
        def terminal(form, choice=None):
            base = self.tmp / "terminal"
            typed = [form["unit_id"]] + ([choice] if choice else []) + [form[k] for k in tl.META_FIELDS if k != "unit_id"]
            args = SimpleNamespace(base_out=str(base), unit_id=None, no_prompt=False)
            with mock.patch("builtins.input", side_effect=typed):
                return tl.unit_setup(args)

        def page(form):
            self.assertEqual(self.save(form), (200, None))
            return dict(self.recorder.meta)

        def same(a, b):
            self.assertEqual(list(a), list(b))
            self.assertEqual({k: v for k, v in a.items() if k != "session_id"}, {k: v for k, v in b.items() if k != "session_id"})

        same(terminal(INJECTED), page(INJECTED))
        trial = self.tmp / "terminal" / "INJ-9" / "trial_20270101_080000"
        for folder in (trial, self.data / "INJ-9" / "trial_20270101_080000"):
            folder.mkdir(parents=True)
            (folder / "metadata.json").write_text(json.dumps({**INJECTED, "complete": True}))
        post = answers(**{**INJECTED, "unit_id": "inj-9", "phase": "post"})
        same(terminal(post, choice="c"), page(post))

    def test_labels_the_feature_script_would_skip(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "features"))
        import extract_features as ex

        accepted = 0
        for unit in ("AC-07", "INJ-2", "inj-3"):
            for kind in ("", "healthy", "injected", "inverter"):
                for phase in ("", "normal", "pre", "post", "recovery", "pilot"):
                    for fault in ("", "none", "blocked_return_air", "reduced_fan_speed", "loose_front_panel", "dirty"):
                        form = answers(unit_id=unit, unit_type=kind, phase=phase, fault_type=fault)
                        try:
                            meta = ls.check_setup(form)
                        except ls.Refused:
                            try:  # what the page refuses, the feature script must skip too
                                ex.labels(form)
                            except ex.Skip:
                                continue
                            self.fail(f"refused but usable: {unit} {kind} {phase} {fault}")
                        ex.labels(meta)
                        accepted += 1
        self.assertGreater(accepted, 20)

    def test_refused(self):
        for bad in ("..", "...", "INVALID", "invalid", "trial_1", "a/b", "a\\b", "C:", "", "AC-07.", "x" * 41):
            self.assertEqual(self.save(answers(unit_id=bad))[0], 409, bad)
            self.assertEqual(self.options(bad.replace("\\", "%5C").replace("/", "%2F"))[0], 409, bad)
        for change in ({"visit_id": ""}, {"visit_id": "a b"}, {"setpoint_meta": "20 C"}, {"room_air_speed": "nan"},
                       {"room_air_speed_method": "guess"}, {"location": "a\nb"}, {"location": 5}):
            self.assertEqual(self.save(answers(**change))[0], 409, change)
        self.assertEqual(list(self.data.iterdir()), [])

    def test_refused_during_a_trial(self):
        self.save(TEST_UNIT)
        self.post("/api/trials")
        self.assertIn("busy", self.save(answers(unit_id="AC-08"))[1])
        self.assertEqual(self.post("/api/check")[0], 409)
        self.until("saved")

    def test_planned_counts(self):
        for form, planned in ((TEST_UNIT, 20), (INJECTED, 20), (answers(**{**INJECTED, "phase": "recovery"}), 10)):
            self.save(form)
            self.assertEqual(self.state()["planned"], planned)


class Actions(ServerTest):
    def record(self, stage="saved"):
        self.assertEqual(self.post("/api/trials")[0], 200)
        return self.until(stage)

    def undo(self, name, reason=""):
        return self.post("/api/trials/undo", body=json.dumps({"name": name, "reason": reason}))

    def reasons(self):
        return [json.loads(f.read_text())["invalid_reason"] for f in sorted(self.unit.glob("INVALID/trial_*/metadata.json"))]

    def later(self):
        time.sleep(1.1)  # trial folders are named by the second

    def test_undo(self):
        self.assertIsNone(self.state()["undoable"])
        self.assertEqual(self.undo("trial_x")[0], 409)
        first = self.record()["undoable"]["name"]
        self.later()
        second = self.record()["undoable"]["name"]
        self.assertEqual(self.undo(first)[0], 409)  # only the newest
        self.assertEqual(self.undo(second, "  unit was off  "), (200, {}))
        state = self.state()
        self.assertEqual((state["stage"], state["saved"], state["invalid"], state["undoable"]["name"]), ("undone", 1, 1, first))
        self.assertEqual(self.undo(first)[0], 200)
        self.assertEqual(self.reasons(), ["undone by the researcher", "unit was off"])

    def test_undo_after_a_restart_and_pair_ids(self):
        self.recorder.save_setup(INJECTED)
        self.record()
        self.later()
        self.record()
        unit = self.data / "INJ-9"
        other = ls.Recorder(self.recorder.port, ls.settings(self.data, [1, 2, 3, 4]), "simulation", None, None)
        self.addCleanup(other.close)
        other.save_setup(INJECTED)
        newest = other.state["undoable"]["name"]
        other.undo(newest, "")
        self.assertEqual([json.loads((f / "metadata.json").read_text())["pair_id"] for f in sorted(unit.glob("trial_*"))], ["1"])

    def test_get_current_data_again(self):
        self.recorder.port.late_fetches = 1000
        state = self.record("incomplete")
        offered = state["refetch"]["name"]
        self.assertIsNone(state["undoable"])
        ask = lambda name: self.post("/api/trials/refetch", body=json.dumps({"name": name}))
        self.assertEqual(ask("trial_x")[0], 409)
        self.recorder.args.current_wait = 0
        self.assertEqual(ask(offered)[0], 200)
        state = self.until("incomplete")
        self.assertRegex(state["problems"][0], r"^Current: \d{3} of 600 samples\.$")
        self.recorder.port.late_fetches = 0
        self.assertEqual(ask(offered)[0], 200)
        state = self.until("saved")
        self.assertEqual((state["saved"], state["invalid"], state["refetch"]), (1, 0, None))
        self.assertEqual(len(list(self.unit.glob("trial_*"))), 1)

    def test_no_refetch_after_stop(self):
        self.post("/api/trials")
        self.until("recording")
        self.post("/api/abort")
        self.assertIsNone(self.until("stopped")["refetch"])

    def check(self):
        self.assertEqual(self.post("/api/check"), (200, {}))
        end = time.monotonic() + 10
        while self.state()["checking"] and time.monotonic() < end:
            time.sleep(0.02)
        return self.state()

    def test_check_nodes(self):
        state = self.check()
        self.assertEqual({n["state"] for n in state["nodes"]}, {"connected"}, state["nodes"])
        details = [n["detail"] for n in state["nodes"]]
        self.assertRegex(details[0], r"^\d\d\.\d °C  \d\d %  A .* -51 dBm$")
        self.assertRegex(details[1], r"^\d\.\d\d A  -60 dBm$")
        self.assertRegex(details[2], r"^-(0\.9\d|1\.0\d) -?0\.0\d -?0\.0\d g  -53 dBm$")
        self.assertRegex(details[3], r"^\d\.\d m/s  -54 dBm$")

    def test_check_says_why_the_trial_failed(self):
        self.recorder.port.silent = {4}
        self.record("incomplete")
        state = self.check()
        self.assertEqual(state["nodes"][3], {"id": 4, "state": "missing", "detail": "No reply"})
        self.assertIn("airflow: no answer", state["problems"][0])

    def test_lost_receiver_and_back(self):
        self.post("/api/trials")
        self.until("recording")
        self.recorder.port.unplug()
        state = self.until("incomplete")
        self.assertIn("The receiver connection was lost.", state["problems"])
        self.assertEqual(state["invalid"], 1)
        self.post("/api/trials")
        self.assertIn("not connected", self.until("ready")["message"])
        self.recorder.port.plug()
        self.later()
        self.record()

    def test_unplugged_between_trials(self):
        self.recorder.port.unplug()
        state = self.check()
        self.assertIn("not connected", state["message"])
        self.recorder.port.plug()
        self.assertIsNone(self.check()["message"])


def files_of(unit):
    return {str(f.relative_to(unit)): f.read_bytes() for f in sorted(unit.rglob("metadata.json"))}


class Connection(ServerTest):
    def setUp(self):
        super().setUp()
        self.recorder.watch_s = 0.05

    def until_receiver(self, value, seconds=5):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            state = self.state()
            if state["receiver"] == value:
                return state
            time.sleep(0.02)
        self.fail(f"receiver is {state['receiver']}, expected {value}")

    def test_cable_pulled_while_idle_closes_by_itself(self):
        self.recorder.port.unplug()
        self.assertFalse(self.until_receiver("lost")["cutShort"])
        time.sleep(0.2)  # reconnecting fails quietly and it stays "lost"
        self.assertEqual(self.state()["receiver"], "lost")
        self.recorder.port.plug()
        self.until_receiver("ok")
        self.assertEqual(self.post("/api/trials")[0], 200)
        self.until("saved")

    def test_cable_pulled_during_a_trial_waits_for_continue(self):
        self.recorder.port.unplug_after = 5
        self.assertEqual(self.post("/api/trials")[0], 200)
        state = self.until("incomplete")
        self.assertEqual((state["receiver"], state["cutShort"]), ("lost", True))
        self.assertEqual(len(list((self.unit / tl.INVALID).iterdir())), 1)
        self.assertEqual(self.post("/api/acknowledge"), (409, {"error": "Plug the receiver in first."}))
        self.recorder.port.plug()
        self.assertTrue(self.until_receiver("ok")["cutShort"])
        self.assertEqual(self.post("/api/acknowledge")[0], 200)
        self.assertFalse(self.state()["cutShort"])

    def test_cable_pulled_during_a_node_check(self):
        self.recorder.watch_s = 60  # so that the check notices first
        time.sleep(0.2)
        self.recorder.port.unplug_after = None
        with mock.patch.object(tl, "check_node_link", side_effect=lambda port, *a, **k: (port.unplug(), port.reset_input_buffer())):
            self.assertEqual(self.post("/api/check")[0], 200)
            state = self.until_receiver("lost")
        self.assertFalse(state["cutShort"])
        self.assertIn("connection was lost", state["message"])
        self.recorder.watch_s = 0.05
        self.recorder.port.plug()
        self.assertIsNone(self.until_receiver("ok")["message"])

    def test_silent_receiver_is_a_warning(self):
        self.recorder.silent_s = 0.4
        self.recorder.port.mute = True
        self.until_receiver("silent")
        self.assertFalse(self.recorder.port_lost)
        self.recorder.port.mute = False
        self.until_receiver("ok")

    def test_why_the_port_does_not_open(self):
        self.assertEqual(ls.receiver_state(OSError("could not open port 'COM11': PermissionError(13, 'Access is denied.')")), "busy")
        self.assertEqual(ls.receiver_state(OSError("could not open port 'COM11': FileNotFoundError(2, 'not found')")), "not-found")
        self.assertEqual(ls.receiver_state(OSError("ClearCommError failed")), "lost")


class Editing(ServerTest):
    SETUP = None

    def make(self, unit, when, visit="1", session="s1", phase="normal", fault="none", complete=True, **extra):
        folder = self.data / unit / ("" if complete else tl.INVALID) / f"trial_20270101_{when}"
        folder.mkdir(parents=True)
        meta = answers(unit_id=unit, visit_id=visit, phase=phase, fault_type=fault, location="SBM", setpoint_meta="20",
                       session_id=session, complete=complete, pair_id="")
        (folder / "metadata.json").write_text(json.dumps({**meta, **extra}, indent=2))
        return folder.name

    def injected(self):
        """A pre and a post session of one fault, two trials each, and one invalid pre trial."""
        names = [self.make("INJ-1", when, session="a", phase="pre", fault="loose_front_panel") for when in ("080000", "080200")]
        names += [self.make("INJ-1", when, session="b", phase="post", fault="loose_front_panel") for when in ("090000", "090200")]
        names.append(self.make("INJ-1", "080400", session="a", phase="pre", fault="loose_front_panel", complete=False))
        tl.renumber_pairs(self.data / "INJ-1")
        return names

    def listed(self, unit):
        reply, data = self.ask("GET", f"/api/edit?unit={unit}")
        return reply.status, json.loads(data)

    def send(self, what, **request):
        return self.post(f"/api/edit/{what}", body=json.dumps(request))

    def test_listing(self):
        self.injected()
        self.make("INJ-1", "100000", visit="2", session="c", phase="pre", fault="reduced_fan_speed", location="")
        before = files_of(self.data / "INJ-1")
        status, listed = self.listed("INJ-1")
        self.assertEqual(status, 200)
        self.assertEqual([(v["visit"], v["valid"], v["invalid"]) for v in listed["visits"]], [("1", 4, 1), ("2", 1, 0)])
        visit = listed["visits"][0]
        self.assertEqual((visit["values"]["phase"], visit["shown"]["phase"]), (None, "mixed: post, pre"))
        self.assertEqual([(s["id"], s["values"]["phase"], len(s["trials"])) for s in visit["sessions"]],
                         [("a", "pre", 3), ("b", "post", 2)])
        self.assertEqual(listed["visits"][1]["sessions"][0]["shown"]["location"], "blank")
        self.assertEqual(files_of(self.data / "INJ-1"), before)

    def test_unknown_unit(self):
        self.injected()
        for unit in ("nope", "..", "INJ-1/..", ""):
            self.assertEqual(self.listed(unit), (409, {"error": "There is no such unit."}))

    def test_same_files_as_the_terminal_editor(self):
        self.injected()
        copy = self.tmp / "terminal" / "INJ-1"
        shutil.copytree(self.data / "INJ-1", copy)
        trials = [t for t in tl.scan_unit(copy) if t["session_id"] == "a"]
        with mock.patch("builtins.input", side_effect=["post", "reduced_fan_speed", "Lab", "-", "0.2", "constant", "y"]):
            te.edit(copy, "test", trials)
        changes = {"phase": "post", "fault_type": "reduced_fan_speed", "location": "Lab", "setpoint_meta": "",
                   "room_air_speed": "0.2", "room_air_speed_method": "constant"}
        request = {"unit": "INJ-1", "visit": "1", "session": "a", "changes": changes}
        status, preview = self.send("preview", **request)
        self.assertEqual((status, preview["trials"], len(preview["changes"])), (200, 3, 6))
        self.assertIn({"label": "phase", "now": "pre", "after": "post"}, preview["changes"])
        self.assertIn({"label": "set point (deg C)", "now": "20", "after": "blank"}, preview["changes"])
        self.assertEqual((preview["moved"], preview["pairs"]), (0, []))  # a whole group moved, so the numbers stay
        self.assertEqual(self.send("save", **request, token=preview["token"]), (200, {"saved": 3}))
        self.assertEqual(files_of(self.data / "INJ-1"), files_of(copy))

    def test_preview_shows_pair_changes(self):
        self.injected()
        request = {"unit": "INJ-1", "visit": "1", "session": "a", "changes": {"phase": "post"}}
        _, preview = self.send("preview", **request)
        self.assertEqual(preview["moved"], 2)
        self.assertEqual(preview["pairs"], [{"visit": "1", "session": "b", "from": "1 to 2", "to": "3 to 4"}])

    def test_untouched_and_unchanged_fields(self):
        self.injected()
        before = files_of(self.data / "INJ-1")
        status, preview = self.send("preview", unit="INJ-1", visit="1", session="a", changes={"location": "SBM"})
        self.assertEqual((status, preview["changes"], preview["token"]), (200, [], None))
        self.assertEqual(self.send("save", unit="INJ-1", visit="1", session="a", changes={}, token=None)[0], 409)
        self.assertEqual(files_of(self.data / "INJ-1"), before)

    def test_all_sessions_but_not_phase_or_fault(self):
        self.injected()
        request = {"unit": "INJ-1", "visit": "1", "session": None}
        self.assertEqual(self.send("preview", **request, changes={"phase": "post"})[0], 409)
        _, preview = self.send("preview", **request, changes={"location": "Lab"})
        self.assertEqual(preview["trials"], 5)
        self.assertEqual(self.send("save", **request, changes={"location": "Lab"}, token=preview["token"])[0], 200)
        self.assertEqual({t["location"] for t in tl.scan_unit(self.data / "INJ-1")}, {"Lab"})

    def test_refused_labels_and_values(self):
        self.injected()
        self.make("TEST-9", "070000", session="h")
        injected = {"unit": "INJ-1", "visit": "1", "session": "a"}
        healthy = {"unit": "TEST-9", "visit": "1", "session": "h"}
        for request, changes in ((injected, {"phase": ""}), (injected, {"fault_type": "none"}), (healthy, {"phase": "post"}),
                                 (healthy, {"fault_type": "reduced_fan_speed"}), (injected, {"setpoint_meta": "cold"}),
                                 (injected, {"room_air_speed_method": "guess"}), (injected, {"visit_id": "9"})):
            status, reply = self.send("preview", **request, changes=changes)
            self.assertEqual(status, 409, (changes, reply))
        self.assertEqual(self.send("preview", **healthy, changes={"phase": "", "fault_type": ""})[0], 200)

    def test_files_changed_after_the_preview(self):
        self.injected()
        request = {"unit": "INJ-1", "visit": "1", "session": "a", "changes": {"location": "Lab"}}
        _, preview = self.send("preview", **request)
        self.make("INJ-1", "110000", session="d", phase="pre", fault="loose_front_panel")
        status, reply = self.send("save", **request, token=preview["token"])
        self.assertEqual(status, 409)
        self.assertIn("changed since the preview", reply["error"])
        self.assertNotIn("Lab", {t["location"] for t in tl.scan_unit(self.data / "INJ-1")})

    def test_invalidate_one_trial_then_the_rest(self):
        names = self.injected()
        request = {"unit": "INJ-1", "visit": "1", "session": "a"}
        self.assertEqual(self.send("invalidate", **request, names=[names[0]], reason=" ")[0], 409)
        self.assertEqual(self.send("invalidate", **request, names=[names[4]], reason="x")[0], 409)  # already invalid
        self.assertEqual(self.send("invalidate", **request, names=[names[2]], reason="x")[0], 409)  # another session
        self.assertEqual(self.send("invalidate", unit="INJ-1", visit="1", session=None, names=names[:2], reason="x")[0], 409)
        self.assertEqual(self.send("invalidate", **request, names=[names[0]], reason="door was open"), (200, {"moved": 1}))
        moved = json.loads((self.data / "INJ-1" / tl.INVALID / names[0] / "metadata.json").read_text())
        self.assertEqual((moved["invalid_reason"], moved["invalid_by"]), ("door was open", "editor"))
        self.assertEqual(self.send("invalidate", **request, names=[names[1]], reason="x"), (200, {"moved": 1}))
        self.assertEqual([t["invalid"] for t in tl.scan_unit(self.data / "INJ-1") if t["session_id"] == "a"], [True] * 3)
        self.assertEqual(sorted(t["pair_id"] for t in tl.scan_unit(self.data / "INJ-1") if not t["invalid"]), ["1", "2"])

    def test_record_page_counts_follow(self):
        names = self.injected()
        self.recorder.save_setup(answers(unit_id="INJ-1", unit_type="injected", visit_id="1", phase="pre", fault_type="loose_front_panel"))
        self.assertEqual((self.state()["saved"], self.state()["invalid"]), (2, 1))
        self.send("invalidate", unit="INJ-1", visit="1", session="a", names=names[:1], reason="x")
        self.assertEqual((self.state()["saved"], self.state()["invalid"]), (1, 2))

    def test_refused_while_recording(self):
        self.injected()
        self.recorder.save_setup(TEST_UNIT)
        self.assertEqual(self.post("/api/trials")[0], 200)
        request = {"unit": "INJ-1", "visit": "1", "session": "a"}
        self.assertEqual(self.send("preview", **request, changes={"location": "Lab"})[0], 409)
        self.assertEqual(self.send("invalidate", **request, names=["x"], reason="x")[0], 409)
        self.assertEqual(self.listed("INJ-1")[0], 200)
        self.until("saved")


class Live(ServerTest):
    def setUp(self):
        super().setUp()
        self.recorder.watch_s = 0.05
        self.recorder.live_hold_s = 0.6

    def watch(self, done, seconds=5):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.assertEqual(self.post("/api/live")[0], 200)
            state = self.state()
            if done(state["live"]):
                return state["live"]
            time.sleep(0.05)
        self.fail(f"live readings: {state['live']}")

    def test_every_node(self):
        live = self.watch(lambda live: all(n["state"] == "ok" for n in live))
        labels = {n["id"]: [label for label, _ in n["values"]] for n in live}
        self.assertEqual(labels[1], ["Temperature", "Humidity", *(tl.probe_name(p) for p in "ABC")])
        self.assertEqual(labels[2], ["Current", "Row age"])
        self.assertEqual(labels[3], ["X", "Y", "Z"])
        self.assertEqual(labels[4], ["Airspeed", "Sensor"])
        self.assertTrue(all(isinstance(n["signal"], int) for n in live))
        self.assertEqual(self.state()["nodes"], [{"id": n, "state": "unknown"} for n in (1, 2, 3, 4)])

    def test_silent_node_and_no_current_rows(self):
        self.recorder.port.silent = {3}
        self.recorder.port.current_off = True
        self.recorder.latest = lambda: []
        live = self.watch(lambda live: all(n["state"] != "waiting" for n in live))
        self.assertEqual([n["state"] for n in live], ["ok", "missing", "missing", "ok"])
        self.assertEqual((live[2]["note"], live[1]["note"]), ("No reply", "No rows in Supabase yet"))

    def test_stops_when_the_page_stops_asking_and_writes_nothing(self):
        before = sorted(self.data.rglob("*"))
        self.watch(lambda live: live[0]["state"] == "ok")
        time.sleep(1.5)
        with mock.patch.object(tl, "check_node_link", wraps=tl.check_node_link) as asked:
            time.sleep(0.5)
        self.assertEqual(asked.call_count, 0)
        self.assertEqual(sorted(self.data.rglob("*")), before)

    def test_a_trial_starts_right_after(self):
        self.watch(lambda live: live[0]["state"] == "ok")
        self.assertEqual(self.post("/api/trials")[0], 200)
        state = self.until("saved", "incomplete")
        self.assertEqual(state["stage"], "saved", state["problems"])

    def test_a_cable_pulled_while_watching(self):
        self.watch(lambda live: live[0]["state"] == "ok")
        self.recorder.port.unplug()
        end = time.monotonic() + 5
        while self.state()["receiver"] != "lost" and time.monotonic() < end:
            self.post("/api/live")
            time.sleep(0.05)
        self.assertEqual(self.state()["receiver"], "lost")


class VibrationCheck(ServerTest):
    def test_spectrum_shows_the_pretend_blower_and_saves_nothing(self):
        before = sorted(Path(self.recorder.args.base_out).rglob("*"))
        self.assertEqual(self.post("/api/vibration", body='{"on": true}')[0], 200)
        self.assertEqual(self.post("/api/vibration", body='{"on": true}')[0], 409)  # busy
        seen = None
        for _ in range(100):
            self.post("/api/live")  # the page keeps asking while the Live tab is open
            seen = self.recorder.state["vibration"]
            if seen["amp"]:
                break
            time.sleep(0.1)
        self.assertEqual((len(seen["amp"]), seen["peak"]), (500, 20.0))
        for _ in range(120):  # 12 s here is 120 s for the pretend nodes: past their 60 s, so START went out again
            self.post("/api/live")
            time.sleep(0.1)
        later = self.recorder.state
        self.assertTrue(later["vibration"]["running"])
        self.assertGreater(later["vibration"]["seconds"], 70)
        self.assertEqual([n["state"] for n in later["live"] if n["id"] != 2], ["ok", "ok", "ok"])
        self.post("/api/vibration", body='{"on": false}')
        for _ in range(50):
            if not self.recorder.busy:
                break
            time.sleep(0.1)
        self.assertFalse(self.recorder.state["vibration"]["running"])
        self.assertEqual(sorted(Path(self.recorder.args.base_out).rglob("*")), before)


class RealPort(unittest.TestCase):
    def test_starts_without_the_receiver(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            recorder = ls.real("COM250", Path(tmp), [1, 3, 4])  # the nodes without Supabase
            try:
                self.assertTrue(recorder.port_lost)
                self.assertEqual(recorder.state["receiver"], "not-found")
                self.assertIn("not found on COM250", recorder.state["message"])
                recorder.save_setup(TEST_UNIT)
                recorder.start_trial()
            finally:
                recorder.close()
            self.assertIn("not connected", recorder.state["message"])
            self.assertEqual(recorder.state["stage"], "ready")
            self.assertEqual(list(Path(tmp).glob("*/trial_*")), [])


class Web(ServerTest):
    def test_page(self):
        for path, kind in (("/logger/", "text/html; charset=utf-8"), ("/a.js", "text/javascript"), ("/a.woff2", "font/woff2")):
            reply, _ = self.ask("GET", path)
            self.assertEqual((reply.status, reply.headers["Content-Type"]), (200, kind))
        self.assertEqual(self.ask("GET", "/logger")[0].headers["Location"], "/logger/")

    def test_nothing_outside_the_page_folder(self):
        for path in ("/../secret.json", "/logger/../../secret.json", "/..%2fsecret.json", "/..\\secret.json", "/C:/Windows/win.ini",
                     "//secret.json", "/missing.js", "/api/other"):
            self.assertEqual(self.ask("GET", path)[0].status, 404, path)

    def test_other_websites_are_refused(self):
        self.assertEqual(self.ask("GET", "/api/state", Host="evil.example")[0].status, 403)
        for origin in ("http://evil.example", "http://127.0.0.1:5173", "null", None):
            self.assertEqual(self.post("/api/trials", Origin=origin)[0], 403, origin)
        self.assertEqual(self.state()["stage"], "ready")

    def test_requests_that_are_not_valid(self):
        self.assertEqual(self.post("/api/trials", Content_Type="text/plain")[0], 400)
        self.assertEqual(self.post("/api/trials", body="not json")[0], 400)
        self.assertEqual(self.post("/api/trials", body="[]")[0], 400)
        self.assertEqual(self.post("/api/trials", body=json.dumps({"x": "a" * ls.MAX_BODY}))[0], 413)
        self.assertEqual(self.post("/api/other")[0], 404)

    def test_one_program_per_address(self):
        with self.assertRaises(OSError):
            ls.Server(self.recorder, web_port=self.server.server_port, dist=self.dist)

    def test_port_in_use(self):
        with self.assertRaisesRegex(SystemExit, "already running"):
            ls.run(self.recorder, web_port=self.server.server_port, browser=False)
        self.assertFalse(self.recorder.worker.is_alive())

    def test_signal_while_nothing_happens(self):
        with mock.patch.object(ls, "SIGNAL_S", 0.05):
            reply, next_state = self.listen()
            next_state()
            self.assertIn("event: signal", [reply.readline().decode().strip() for _ in range(4)])
            reply.close()


if __name__ == "__main__":
    unittest.main()
