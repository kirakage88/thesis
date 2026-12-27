"""Web page for the trial logger. Plan: documents/plans/2026-12-25_logger_build_phases.md

    python codes/experiment/logger/logger_server.py                  (real receiver on COM11)
    python codes/experiment/logger/logger_server.py --port COM7
    python codes/experiment/logger/logger_server.py --simulate       (pretend receiver, nothing is kept;
                                                 type unplug or plug here to act out a pulled cable)

This program alone uses the receiver and writes files. The page only shows the state and sends commands,
so closing or reloading it never stops a trial. It listens on 127.0.0.1 only.
Sampling, checks and saved files are trial_logger.py's own. Do not run both at once: they need the same COM port.
"""
import argparse
import hashlib
import json
import os
import math
import queue
import re
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import trial_editor as te
import trial_logger as tl
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "features"))
from extract_features import RATE, WINDOW_S, spectrum  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
DIST = ROOT / "dashboards" / "dist"
BUILD = "npm --prefix dashboards run build"
WEB_PORT = 8765
DEV_PORT = 5173  # Vite, used only while working on the page
SIGNAL_S = 2  # the page counts the program as lost after 5 s without a signal
MAX_BODY = 20_000
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".woff2": "font/woff2",
         ".svg": "image/svg+xml", ".png": "image/png", ".json": "application/json"}  # Windows does not know them all

PHASES = [p for p in te.FIELDS["phase"][1] if p != "normal"]  # injected units
FAULTS = [f for f in te.FIELDS["fault_type"][1] if f != "none"]
METHODS = list(te.FIELDS["room_air_speed_method"][1])
NO_REPLY = {"NO REPLY": "No reply", "NO DATA": "No data in Supabase", "NO RECENT ROWS": "No recent data",
            "UNREACHABLE": "Supabase not reachable"}


class Refused(Exception):
    """A command that cannot be done now. The page shows the message."""


# ---------------------------------------------------------------- the setup form (the terminal's questions)
def check_setup(form):
    """The page's answers -> the same values the terminal would save, or Refused.
    Also refuses labels that features/extract_features.py would skip."""
    def text(key):
        value = form.get(key, "")
        if not isinstance(value, str) or not value.isprintable() or len(value) > 80:
            raise Refused(f"{key} is not valid.")
        return value.strip()

    unit_id = unit_name(text("unit_id"))
    meta = {"unit_id": unit_id, **{k: text(k) for k in tl.META_FIELDS if k != "unit_id"}}
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,20}", meta["visit_id"]):
        raise Refused("Visit: give a number or a short name without spaces.")
    kind = "injected" if unit_id.upper().startswith("INJ-") else "healthy"
    if meta["unit_type"].lower() in ("healthy", "injected") and meta["unit_type"].lower() != kind:
        raise Refused(f"Unit type does not fit: the ID {unit_id} means a{'n injected' if kind == 'injected' else ' healthy'} unit. "
                      "Injected IDs start with INJ-.")
    meta["phase"], meta["fault_type"] = meta["phase"].lower(), meta["fault_type"].lower()
    check_labels(unit_id, meta["phase"], meta["fault_type"])
    for key in ("setpoint_meta", "room_air_speed", "room_air_speed_method"):
        check_value(key, meta[key])
    return meta


def check_labels(unit_id, phase, fault):
    """Refuse a phase and fault that extract_features.py would skip."""
    injected = unit_id.upper().startswith("INJ-")
    if injected and (phase not in PHASES or fault not in FAULTS):
        raise Refused("An injected unit needs a phase (pre, post or recovery) and a fault.")
    if not injected and (phase not in ("", "normal") or fault not in ("", "none")):
        raise Refused("A healthy unit has the phase normal and the fault none. Injected IDs start with INJ-.")


def check_value(key, value):
    if key in te.NUMERIC:
        try:
            if value and not math.isfinite(float(value)):
                raise ValueError
        except ValueError:
            raise Refused(f"{te.FIELDS[key][0].capitalize()}: give a number, or leave it blank.") from None
    if key == "room_air_speed_method" and value and value not in METHODS:
        raise Refused("Choose a room air speed method from the list.")


def unit_name(raw):
    uid = tl.sanitize_unit_id(raw)
    if not uid or len(uid) > 40 or uid.endswith("."):  # Windows drops a final dot, and "..." is not a folder
        raise Refused("Unit ID: use letters, digits, '.', '_' and '-'. It may not be INVALID or start with trial_.")
    return uid


# ---------------------------------------------------------------- words for the page
def clock_time(name):
    return f"{name[15:17]}:{name[17:19]}" if re.match(r"trial_\d{8}_\d{6}", name) else ""


def can_refetch(entry):
    """Only when asking Supabase again could still help."""
    return (2 in entry.get("nodes", []) and 2 in entry.get("missing_nodes", []) and not entry.get("aborted")
            and not entry.get("receiver_lost") and entry.get("invalid_by") in (None, "auto"))


def explain(folder, meta):
    """Why a trial is not complete, or what was odd about a complete one, in plain words."""
    problems = list(meta.get("sensor_problems") or [])
    if meta.get("complete"):
        return problems
    moved = "Moved to INVALID." if folder.parent.name == tl.INVALID else ""
    if meta.get("aborted"):
        return [f"You stopped it. {moved}".strip()]
    reason = json.loads((folder / "metadata.json").read_text()).get("invalid_reason", "")
    out = ["The receiver connection was lost."] if meta.get("receiver_lost") else []
    out += [f"{tl.NODES[int(n)][0].capitalize()}: {got} of {want} samples."
            for n, got, want in re.findall(r"node (\d) (\d+)/(\d+) samples", reason)]
    if meta.get("current_boots", 0) > 1:
        out.append("The current node restarted during the trial.")
    return out + problems + [f"{moved} Record it again.".strip()]


def reading(node, live):
    """The latest raw reading of a node, as short text."""
    if not live:
        return ""
    if node == 1:
        probes = "  ".join(f"{p} {x:.1f}" if x == x else f"{p} bad" for p, x in zip("ABC", live[2:5]))
        return f"{live[0]:.1f} °C  {live[1]:.0f} %  {probes}"
    if node == 2:
        return "Clipped, check wiring" if live[0] is None else f"{live[0]:.2f} A"
    if node == 3:
        return " ".join(f"{x / tl.COUNTS_PER_G:.2f}" for x in live[:3]) + " g"
    return f"{live[0]:.1f} m/s"


def trial_means(folder, nodes):
    """{node: text}: the raw mean of each node's readings in one trial. Invalid readings are left out."""
    def mean(rows, width):
        columns = [[x for x in (row[i] for row in rows) if x == x] for i in range(width)]
        return [sum(c) / len(c) if c else float("nan") for c in columns]

    out = {}
    for node in nodes:
        values = mean([v for _, v, _ in tl.read_raw(Path(folder), node).values()], len(tl.NODES[node][2]))
        if all(x != x for x in values):
            continue
        if node == 1:
            values += mean([probes for _, *probes in tl.read_probes(Path(folder))], 3)
        out[node] = reading(node, values)
    return out


def live_view(node, got, echoes):
    """One node's card on the Live tab, from its latest echo. Values are raw."""
    if got:
        v = got[3]
        if node == 1:
            values = [("Temperature", f"{v[0]:.1f} °C"), ("Humidity", f"{v[1]:.0f} %")]
            values += [(tl.probe_name(p), f"{x:.1f} °C" if x == x else "bad") for p, x in zip("ABC", v[2:5])]
        elif node == 3:
            values = [(axis, f"{x / tl.COUNTS_PER_G:.3f} g") for axis, x in zip("XYZ", v[:3])]
        else:
            values = [("Airspeed", f"{v[0]:.2f} m/s"), ("Sensor", f"{v[1]:.3f} V")]
        return {"state": "ok", "values": [list(x) for x in values], "signal": got[1], "note": ""}
    note = ("It answers, but with the wrong readings. Flash this node and the receiver with the latest sketches."
            if echoes else "No reply")
    return {"state": "missing", "values": [], "signal": echoes[-1][1] if echoes else None, "note": note}


def live_current(rows, now_ms):
    """The current node's card, from its newest row in Supabase (its data goes by Wi-Fi)."""
    samples = rows[0].get("samples") if rows else None
    if not samples:
        return {"state": "missing", "values": [], "signal": None, "note": "No rows in Supabase yet"}
    age = max(0, (now_ms - rows[0]["t_first_utc_ms"]) / 1000)
    last = samples[-1]
    note = "Clipped, check the wiring" if last is None else f"No new row for {age:.0f} s" if age >= 10 else ""
    values = [["Current", "clipped" if last is None else f"{last:.3f} A"], ["Row age", f"{age:.0f} s"]]
    return {"state": "missing" if note else "ok", "values": values, "signal": rows[0].get("rssi"), "note": note}


def receiver_state(error):
    """Why the port does not work: in use by another program, not there, or lost while open."""
    text = str(error)
    if "PermissionError" in text or "Access is denied" in text:
        return "busy"
    return "not-found" if "could not open" in text else "lost"


# ---------------------------------------------------------------- the state and the one thread that records
class Recorder:
    """Owns the receiver. One worker thread does one job at a time; the web threads only read `state` and add jobs.
    Short file work (setup, undo) is done at once, under the same lock, and only while no job runs."""

    settle_s = 2  # the receiver board may restart when its port is opened
    watch_s = 1  # between jobs, how often the port is checked
    silent_s = 12  # the receiver sends a status line every 5 s
    live_hold_s = 3  # live readings stop this long after the page last asked

    def __init__(self, port, args, mode, fetch, latest):
        self.port, self.args, self.fetch, self.latest = port, args, fetch, latest
        self.meta = None  # set by the setup form
        self.port_lost = False
        self.changed = threading.Condition(threading.RLock())
        self.version = 0
        self.busy = False
        self.stop = threading.Event()
        self.jobs = queue.Queue()
        self.heard = {}  # node: (packets, when the last one came), to notice a node that goes quiet
        self.heard_at = self.watched_at = time.monotonic()  # last line from the receiver, last check of the port
        self.live_until = 0
        self.live_current_thread = None
        self.vibration_stop = threading.Event()
        last = tl.load_last_trial(args.base_out)
        self.last_incomplete = None if not last or last.get("complete", True) else last  # for the node check
        self.state = {"mode": mode, "stage": "setup", "progress": 0, "secondsLeft": tl.TRIAL_S, "message": None,
                      "problems": [], "setup": None, "saved": 0, "invalid": 0, "planned": tl.TRIALS_PER_VISIT,
                      "undoable": None, "refetch": None, "checking": False, "nodes": self.blank_nodes(),
                      "receiver": "ok", "cutShort": False, "means": {}, "vibration": None,
                      "live": [{"id": n, "state": "waiting", "values": [], "signal": None, "note": ""} for n in args.nodes]}
        self.worker = threading.Thread(target=self.work, name="recorder")
        self.worker.start()

    # ---- state
    def update(self, **changes):
        with self.changed:
            self.state = {**self.state, **changes}  # a new dict, so a reader never sees half a change
            self.version += 1
            self.changed.notify_all()

    def blank_nodes(self, state="unknown"):
        return [{"id": n, "state": state} for n in self.args.nodes]

    def set_node(self, node, **view):
        with self.changed:
            self.update(nodes=[{"id": node, **view} if n["id"] == node else n for n in self.state["nodes"]])

    def set_live(self, node, view):
        with self.changed:
            live = [{"id": node, **view} if n["id"] == node else n for n in self.state["live"]]
            if live != self.state["live"]:
                self.update(live=live)

    def receiver_is(self, value):
        with self.changed:
            old = self.state["receiver"]
            if value == old or (value == "not-found" and old == "lost"):  # a pulled cable stays "lost"
                return
            back = value == "ok" and old != "silent"
            self.update(receiver=value, **({"message": None} if back else {}))

    def lose(self, error):
        self.port_lost = True
        self.receiver_is(receiver_state(error))

    def summary(self):
        """Read from the folders each time, so it is right after a restart or an edit."""
        if not self.meta:
            return {}
        entries = tl.scan_unit(self.args.out)
        group = [e for e in entries if tl.group_key(e) == tl.group_key(self.meta)]
        valid = [e for e in group if not e["invalid"] and e.get("complete", True)]
        def named(e):
            return {"name": e["name"], "time": clock_time(e["name"])}
        means = {}
        if valid and valid[-1] is group[-1]:  # not after a trial that was incomplete or undone
            try:
                means = trial_means(valid[-1]["folder"], self.args.nodes)
            except (OSError, ValueError, KeyError) as e:  # a damaged file must not stop the logger
                print(f"  means not shown: {e}")
        return {"saved": len(valid), "invalid": sum(e["invalid"] for e in group), "means": means,
                "planned": tl.expected_trials(self.meta.get("phase")),
                "undoable": named(valid[-1]) if valid else None,
                "refetch": named(entries[-1]) if entries and can_refetch(entries[-1]) else None}

    def entry(self, name):
        return next(e for e in tl.scan_unit(self.args.out) if e["name"] == name)

    def free(self, needs_unit=True):
        """Call with the lock held."""
        if self.busy:
            raise Refused("The logger is busy. Wait until it is done.")
        if needs_unit and not self.meta:
            raise Refused("Choose a unit first.")

    def queue_job(self, job, **shown):
        """Call with the lock held."""
        self.busy = True
        self.update(message=None, problems=[], **shown)
        self.jobs.put(job)

    # ---- commands from the page
    def units(self):
        base = Path(self.args.base_out)
        names = [d.name for d in base.iterdir() if d.is_dir()] if base.exists() else []
        return sorted(n for n in names if tl.sanitize_unit_id(n) == n)

    def setup_options(self, raw):
        """What the terminal shows and offers once it knows the unit_id. Changes nothing."""
        unit_dir = tl.find_unit_dir(self.args.base_out, unit_name(raw))
        unit_id = unit_dir.name
        entries = tl.scan_unit(unit_dir) if unit_dir.is_dir() else []
        groups = {}
        for e in entries:
            groups.setdefault(tl.group_key(e), []).append(e)
        last = entries[-1] if entries else {}
        injected = unit_id.upper().startswith("INJ-")
        visit = tl.next_visit_id(entries) if entries else "1"
        fresh = {**dict.fromkeys(tl.META_FIELDS, ""), "unit_id": unit_id, "visit_id": visit,
                 **{k: str(last.get(k) or "") for k in tl.STATIC_FIELDS},
                 "phase": "" if injected else "normal", "fault_type": "" if injected else "none"}

        def values(trial):  # the form filled as that trial was, to continue its visit
            filled = {k: str(trial.get(k) or "") for k in tl.META_FIELDS}
            filled.update(unit_id=unit_id, visit_id=filled["visit_id"] or visit)
            return filled

        sessions = [{"visit": v, "phase": p, "fault": f, "valid": sum(not e["invalid"] for e in g),
                     "invalid": sum(e["invalid"] for e in g),
                     "days": sorted({f"{e['name'][6:10]}-{e['name'][10:12]}-{e['name'][12:14]}" for e in g}),
                     "values": values(g[-1])}
                    for (v, p, f), g in sorted(groups.items(), key=lambda x: x[1][-1]["name"], reverse=True)]  # newest first
        return {"unit": unit_id, "sessions": sessions, "fresh": fresh}

    def save_setup(self, form):
        """The same as answering the terminal's questions after `n`."""
        meta = check_setup(form)
        with self.changed:
            self.free(needs_unit=False)
            unit_dir = tl.find_unit_dir(self.args.base_out, meta["unit_id"])
            unit_dir.mkdir(parents=True, exist_ok=True)
            tl.renumber_pairs(unit_dir)  # also fixes pair_id in trials saved earlier
            self.args.out = str(unit_dir)
            self.meta = {"unit_id": unit_dir.name, "session_id": f"{datetime.now():%Y%m%d_%H%M%S}",
                         **{k: meta[k] for k in tl.META_FIELDS if k != "unit_id"}}
            counts = self.summary()
            self.update(stage="complete" if counts["saved"] >= counts["planned"] else "ready", message=None, problems=[],
                        setup={k: self.meta[k] for k in tl.META_FIELDS}, nodes=self.blank_nodes(), **counts)

    def start_trial(self):
        with self.changed:
            self.free()
            if self.state["saved"] >= self.state["planned"]:
                raise Refused("This visit already has all its trials.")
            self.stop.clear()
            self.heard = {}
            self.queue_job(self.trial, stage="starting", progress=0, secondsLeft=tl.TRIAL_S, means={},
                           nodes=self.blank_nodes("waiting"))

    def abort_trial(self):
        with self.changed:
            if self.state["stage"] != "recording":
                raise Refused("No trial is recording.")
            self.stop.set()

    def undo(self, name, reason):
        if not isinstance(reason, str):
            raise Refused("The reason is not valid.")
        with self.changed:
            self.free()
            last = self.summary()["undoable"]
            if not last or last["name"] != name:
                raise Refused("That is no longer the last trial. Look again.")
            tl.move_invalid(self.entry(name)["folder"], reason.strip()[:200] or "undone by the researcher", "undo")
            tl.renumber_pairs(self.args.out)
            self.update(stage="undone", message=None, problems=[], nodes=self.blank_nodes(), **self.summary())

    def refetch(self, name):
        with self.changed:
            self.free()
            offered = self.summary()["refetch"]
            if not offered or offered["name"] != name:
                raise Refused("There is no current data to get for that trial.")
            folder = self.entry(name)["folder"]
            self.queue_job(lambda: self.get_current_again(folder), stage="refetching",
                           nodes=[{"id": n, "state": "waiting"} if n == 2 else {"id": n, "state": "unknown"} for n in self.args.nodes])

    def check(self):
        with self.changed:
            self.free(needs_unit=False)  # the nodes can be checked before choosing a unit
            self.queue_job(self.check_nodes, checking=True, nodes=self.blank_nodes("checking"))

    def acknowledge(self):
        """The researcher has seen that a trial was cut short."""
        with self.changed:
            if self.port_lost:
                raise Refused("Plug the receiver in first.")
            self.update(cutShort=False)

    def watch_live(self):
        """The Live tab asks about once a second. Ignored while a job runs: the port is taken."""
        with self.changed:
            if self.busy:
                if (self.state["vibration"] or {}).get("running"):
                    self.live_until = time.monotonic() + self.live_hold_s  # the check goes on while the page asks
                return
            if time.monotonic() >= self.live_until:  # a new visit to the tab: do not show old readings
                for node in self.args.nodes:
                    self.set_live(node, {"state": "waiting", "values": [], "signal": None, "note": ""})
            self.live_until = time.monotonic() + self.live_hold_s
            if 2 in self.args.nodes and not (self.live_current_thread and self.live_current_thread.is_alive()):
                self.live_current_thread = threading.Thread(target=self.follow_current, daemon=True)
                self.live_current_thread.start()

    # ---- the vibration spectrum on the Live tab, not a trial: nothing is saved (runs until stopped)
    def check_vibration(self, on):
        with self.changed:
            if not on:
                self.vibration_stop.set()
                return
            self.free(needs_unit=False)
            if 3 not in self.args.nodes or isinstance(self.port, tl.NoPort):
                raise Refused("The vibration node is not part of this run.")
            if self.port_lost:
                raise Refused("Plug the receiver in first.")
            self.vibration_stop.clear()
            self.live_until = time.monotonic() + self.live_hold_s
            self.queue_job(self.vibration, vibration={"running": True, "seconds": 0, "rms": None, "peak": None,
                                                      "amp": [], "note": ""})

    def vibration(self):
        """Start the nodes and, once a second, show their readings and the vibration spectrum of the last 10 s.
        A node records for 60 s, so START is sent again until the page stops asking. Nothing is saved."""
        window = WINDOW_S * RATE["vibration"]
        counts_to_ms2 = 9.80665 / tl.COUNTS_PER_G  # the mean is removed, so no offset is needed
        samples = deque(maxlen=window)
        newest = {}  # node: (packet, when it came)
        collected = 0
        shown = carded = time.monotonic()

        def show(**change):
            self.update(vibration={**self.state["vibration"], **change})

        def start():
            trial_id = self.trial_id = (getattr(self, "trial_id", int(time.time())) % 60000) + 1
            self.port.reset_input_buffer()
            self.port.write(f"s {trial_id}\n".encode())
            return trial_id, set(), time.monotonic()

        try:
            trial_id, seen, began = start()
            while not self.vibration_stop.is_set() and not self.stop.is_set() and time.monotonic() < self.live_until:
                d = tl.parse_data_line(self.port.readline().decode("ascii", "replace").strip())
                now = time.monotonic()
                if d and d["trial"] == trial_id:
                    newest[d["node"]] = (d, now)
                    if d["node"] == 3 and d["seq"] not in seen:
                        seen.add(d["seq"])
                        samples.extend(d["samples"])
                        collected += len(d["samples"])
                heard = newest[3][1] if 3 in newest else began
                if len(seen) * tl.PER_PACKET[3] >= tl.TRIAL_S * RATE["vibration"] or now - max(heard, began) > 5:
                    trial_id, seen, began = start()  # the 60 s are over, or the node went quiet: ask again
                if now - carded >= 0.25:  # the cards, as often as the normal Live tab
                    carded = now
                    self.show_packets(newest, now)
                if now - shown < 1:
                    continue
                shown = now
                if 3 in newest and now - newest[3][1] > 5:
                    samples.clear()
                    show(note="No data from the vibration node. Is it on?")
                elif len(samples) >= 2 * RATE["vibration"]:
                    xyz = np.array(samples, float) * counts_to_ms2
                    amp = spectrum(xyz, RATE["vibration"], window)
                    rms = float(np.sqrt(((xyz - xyz.mean(axis=0)) ** 2).mean(axis=0).sum()))
                    show(seconds=collected // RATE["vibration"], rms=rms, note="",
                         peak=(int(np.argmax(amp)) + 1) / WINDOW_S, amp=[round(float(a), 5) for a in amp])
                elif not samples and collected == 0 and now - began > 4:
                    show(note="No data from the vibration node. Is it on?")
            self.port.write(b"a\n")
        finally:
            show(running=False)

    def show_packets(self, newest, now):
        """The Live tab's cards during the vibration check, from the newest data packet of each node.
        A packet holds several samples (ambient and airflow: one second), so they are stepped through as time passes."""
        for node in self.args.nodes:
            if node == 2 or node not in newest:  # the current node has its own thread, follow_current
                continue
            if now - newest[node][1] > 5:
                self.set_live(node, {"state": "missing", "values": [], "signal": None, "note": "No reply"})
                continue
            d, came = newest[node]
            values = list(d["samples"][min(len(d["samples"]) - 1, int((now - came) * tl.NODES[node][1]))])
            if node == 1:
                values += list(d["probes"][:3])
            if node == 4:  # the data packets carry no sensor voltage
                view = {"state": "ok", "values": [["Airspeed", f"{values[0]:.2f} m/s"]], "signal": d["rssi"], "note": ""}
            else:
                view = live_view(node, (None, d["rssi"], None, values), [])
            self.set_live(node, view)

    def follow_current(self):
        """Its own thread: asking Supabase can take seconds and must not hold up the receiver or a Start."""
        while time.monotonic() < self.live_until and not self.stop.is_set():
            try:
                rows = self.latest()
                self.set_live(2, live_current(rows, time.time() * 1000))
            except (OSError, ValueError, KeyError, IndexError, TypeError):
                self.set_live(2, {"state": "missing", "values": [], "signal": None, "note": "Supabase not reachable"})
            time.sleep(self.watch_s)

    # ---- editing saved trials, as trial_editor.py does
    def unit_folder(self, unit):
        if unit not in self.units():
            raise Refused("There is no such unit.")
        return Path(self.args.base_out) / unit

    def edit_list(self, unit):
        """The unit's visits and sessions, with what each field holds. Changes nothing."""
        unit_dir = self.unit_folder(unit)
        visits = {}
        for e in tl.scan_unit(unit_dir):
            visits.setdefault(str(e.get("visit_id") or "?"), []).append(e)

        def described(trials):
            values, shown = {}, {}
            for key in te.FIELDS:
                distinct = {str(t.get(key) or "") for t in trials}
                values[key] = distinct.pop() if len(distinct) == 1 else None  # None: the trials differ
                shown[key] = te.current(trials, key)
            return {"valid": sum(not t["invalid"] for t in trials), "invalid": sum(t["invalid"] for t in trials),
                    "days": sorted({te.day(t["name"]) for t in trials}), "values": values, "shown": shown}

        out = []
        for visit in sorted(visits, key=lambda v: (not v.isdigit(), int(v) if v.isdigit() else 0, v)):
            trials = visits[visit]
            sessions = [{"id": session, **described(group),
                         "trials": [{"name": t["name"], "time": clock_time(t["name"]), "invalid": t["invalid"],
                                     "pair": str(t.get("pair_id") or "")} for t in group]}
                        for session, group in te.sessions_of(trials)]
            out.append({"visit": visit, **described(trials), "sessions": sessions})
        return {"unit": unit, "visits": out}

    def chosen(self, request):
        """(unit folder, trials of the visit, or of one session of it)."""
        unit_dir = self.unit_folder(request.get("unit"))
        visit, session = request.get("visit"), request.get("session")
        trials = [t for t in tl.scan_unit(unit_dir) if str(t.get("visit_id") or "?") == visit
                  and (session is None or str(t.get("session_id") or "") == session)]
        if not trials:
            raise Refused("Those trials are not there any more. Look again.")
        return unit_dir, trials

    def edit_changes(self, request):
        """(unit folder, chosen trials, changes that pass the rules of the setup form)."""
        unit_dir, trials = self.chosen(request)
        asked = request.get("changes")
        if not isinstance(asked, dict) or not set(asked) <= set(te.FIELDS):
            raise Refused("The changes are not valid.")
        changes = {}
        for key, value in asked.items():
            if not isinstance(value, str) or not value.isprintable() or len(value) > 80:
                raise Refused(f"{te.FIELDS[key][0].capitalize()} is not valid.")
            value = value.strip()
            if key in te.PER_SESSION:
                value = value.lower()
                if request.get("session") is None:
                    raise Refused("Phase and fault can only be changed for one session.")
            check_value(key, value)
            if any(str(t.get(key) or "") != value for t in trials):
                changes[key] = value
        if set(changes) & set(te.PER_SESSION):
            for t in trials:
                check_labels(unit_dir.name, changes.get("phase", str(t.get("phase") or "")),
                             changes.get("fault_type", str(t.get("fault_type") or "")))
        return unit_dir, trials, changes

    def fingerprint(self, unit_dir):
        """Changes when any trial of the unit is added, moved or edited."""
        digest = hashlib.sha256()
        for e in tl.scan_unit(unit_dir):
            file = Path(e["folder"]) / "metadata.json"
            digest.update(str(file.relative_to(unit_dir)).encode() + b"\0" + file.read_bytes() + b"\0")
        return digest.hexdigest()

    def edit_preview(self, request):
        with self.changed:
            self.free(needs_unit=False)
            unit_dir, trials, changes = self.edit_changes(request)
            if not changes:
                return {"trials": len(trials), "changes": [], "pairs": [], "moved": 0, "token": None}
            moved, pairs = te.pair_changes(unit_dir, trials, changes)
            return {"trials": len(trials),
                    "changes": [{"label": te.FIELDS[k][0], "now": te.current(trials, k), "after": v or "blank"}
                                for k, v in changes.items()],
                    "pairs": [{"visit": v, "session": s, "from": a, "to": b} for v, s, a, b in pairs],
                    "moved": moved, "token": self.fingerprint(unit_dir)}

    def edit_save(self, request):
        with self.changed:
            self.free(needs_unit=False)
            unit_dir, trials, changes = self.edit_changes(request)
            if not changes:
                raise Refused("Nothing to change.")
            if request.get("token") != self.fingerprint(unit_dir):
                raise Refused("The files changed since the preview. Look at it again.")
            te.apply(unit_dir, trials, changes)
            self.edited(unit_dir)
            return {"saved": len(trials)}

    def edit_invalidate(self, request):
        with self.changed:
            self.free(needs_unit=False)
            unit_dir, trials = self.chosen(request)
            names, reason = request.get("names"), request.get("reason")
            if request.get("session") is None or not isinstance(names, list) or not names:
                raise Refused("Choose a session or some of its trials.")
            if not isinstance(reason, str) or not reason.strip():
                raise Refused("Say why these trials are invalid.")
            valid = [t for t in trials if not t["invalid"] and t["name"] in names]
            if len(valid) != len(set(map(str, names))):
                raise Refused("Some of those trials are not there or already invalid. Look again.")
            for t in valid:
                tl.move_invalid(t["folder"], reason.strip()[:200], "editor")
            tl.renumber_pairs(unit_dir)
            self.edited(unit_dir)
            return {"moved": len(valid)}

    def edited(self, unit_dir):
        """The Record page's counts, after trials of its unit changed."""
        if self.meta and Path(self.args.out).resolve() == unit_dir.resolve():
            counts = self.summary()
            self.update(stage="complete" if counts["saved"] >= counts["planned"] else "ready",
                        message=None, problems=[], **counts)

    def close(self):
        """Stop a running trial, wait until it is saved, then end the worker."""
        self.stop.set()
        self.jobs.put(None)
        self.worker.join()

    # ---- worker thread
    def work(self):
        while True:
            try:
                job = self.jobs.get(timeout=0.1)
            except queue.Empty:
                try:
                    self.idle()
                except Exception:  # the worker must not end
                    traceback.print_exc()
                    time.sleep(self.watch_s)
                continue
            if job is None:
                return
            try:
                job()
            except Refused as e:
                self.failed(str(e))
            except Exception as e:  # keep running: the page shows what went wrong
                traceback.print_exc()
                if self.port_alive():
                    self.failed(f"The logger had a problem: {e}")
                else:
                    self.lose(e)
                    self.failed("The receiver connection was lost. Plug it in, then try again.")
            finally:
                self.heard_at = time.monotonic()  # the job read the port itself
                with self.changed:
                    self.busy = False

    def idle(self):
        """Between jobs: notice a pulled cable or a silent receiver, reconnect, and take live readings."""
        now = time.monotonic()
        live = now < self.live_until
        if isinstance(self.port, tl.NoPort) or (not live and now - self.watched_at < self.watch_s):
            return
        self.watched_at = now
        try:
            if self.port_lost:
                if now - self.heard_at >= self.watch_s:
                    self.heard_at = now
                    self.reopen()
                return
            while self.port.in_waiting:
                self.port.readline()
                self.heard_at = time.monotonic()
            if live:
                self.live_round()
                self.heard_at = time.monotonic()
            self.receiver_is("silent" if time.monotonic() - self.heard_at > self.silent_s else "ok")
        except OSError as e:
            self.lose(e)

    def live_round(self):
        for node in self.args.nodes:
            if node == 2:
                continue  # its own thread, follow_current
            if not self.jobs.empty():
                return  # a command is waiting
            echoes = tl.check_node_link(self.port, node, n=2, wait=0.5)
            got = next((e for e in reversed(echoes) if e[3]), None)
            self.set_live(node, live_view(node, got, echoes))

    def reopen(self):
        """Open the receiver's port again. Raises OSError."""
        try:
            self.port.close()
        except OSError:
            pass
        self.port.open()
        time.sleep(self.settle_s)
        self.port.reset_input_buffer()
        self.port_lost = False
        self.heard_at = time.monotonic()
        self.receiver_is("ok")

    def failed(self, message):
        with self.changed:
            self.busy = False
            self.update(stage="ready" if self.meta else "setup", message=message, checking=False, nodes=self.blank_nodes(), **self.summary())

    def port_alive(self):
        try:
            getattr(self.port, "in_waiting", 0)
            return True
        except OSError:
            return False

    def connect(self):
        """Open the receiver's port again if it was lost."""
        if not self.port_lost and self.port_alive():
            return
        try:
            self.reopen()
        except OSError as e:
            self.lose(e)
            raise Refused("The receiver is not connected. Plug it in, or close the program using its port, "
                          "then try again.") from None

    def done(self, **changes):
        with self.changed:  # together, so that the next command works as soon as the page shows the result
            self.busy = False
            self.update(**changes, **self.summary())

    def trial(self):
        self.live_until = 0
        self.connect()
        folder, ok, meta = tl.run_trial(self.port, self.args, dict(self.meta), fetch=self.fetch,
                                        abort=self.stop.is_set, on_progress=self.progress)
        self.last_incomplete = None if ok else meta
        if meta["receiver_lost"]:
            self.lose(OSError("lost during the trial"))
        if ok:
            counts = self.summary()
            stage = "complete" if counts["saved"] >= counts["planned"] else "saved"
        else:
            stage = "stopped" if meta["aborted"] else "incomplete"
        nodes = [{"id": n, "state": "unknown" if meta["aborted"] else "missing" if n in meta["missing_nodes"] else "connected"}
                 for n in self.args.nodes]
        cut = {"cutShort": True} if meta["receiver_lost"] else {}
        self.done(stage=stage, progress=0, nodes=nodes, problems=explain(folder, meta), **cut)

    def get_current_again(self, folder):
        folder = tl.refetch(folder, self.args, fetch=self.fetch, on_progress=self.progress)
        meta = json.loads((folder / "metadata.json").read_text())
        got = len(tl.read_raw(folder, 2))
        nodes = [{"id": n, "state": "connected" if n == 2 and got >= tl.STEPS else "unknown"} for n in self.args.nodes]
        if meta["complete"]:
            self.last_incomplete = None
            counts = self.summary()
            stage = "complete" if counts["saved"] >= counts["planned"] else "saved"
            problems = meta.get("sensor_problems") or []
        else:
            stage = "incomplete"
            problems = [f"Current: {got} of {tl.STEPS} samples.", *(meta.get("sensor_problems") or []), "It stays in INVALID."]
        self.done(stage=stage, nodes=nodes, problems=problems)

    def check_nodes(self):
        self.live_until = 0
        self.connect()
        reasons = []

        def result(r):
            node, verdict = r["node"], r["verdict"]
            state = "connected" if verdict == "OK" else "weak" if verdict == "WEAK" else "missing"
            detail = NO_REPLY.get(verdict) or reading(node, r["live"])
            if r["rssi"] is not None:
                detail = f"{detail}  {r['rssi']} dBm".strip()
            self.set_node(node, state=state, detail=detail)
            if r["reason"]:
                reasons.append(r["reason"])

        tl.check_connections(self.port, self.args.nodes, fetch=self.latest, last=self.last_incomplete,
                             fetch_window=self.fetch, on_result=result)
        self.done(checking=False, problems=reasons)

    def progress(self, kind, elapsed=0, packets=None, samples=0):
        """Told by run_trial about 4 times a second. Must never disturb the trial."""
        try:
            if kind == "recording":
                left = tl.TRIAL_S - elapsed
                self.update(stage="recording" if left > 0 else "finishing", progress=min(1, elapsed / tl.TRIAL_S),
                            secondsLeft=max(0, left), nodes=[self.node(n, packets[n], elapsed) for n in self.args.nodes])
            elif kind == "current":
                self.set_node(2, state="receiving", got=samples, want=tl.STEPS)
            else:  # aborted or lost: only saving is left
                if kind == "lost":
                    self.lose(OSError("lost during the trial"))
                    self.update(cutShort=True)
                self.update(stage="finishing")
        except Exception:
            traceback.print_exc()

    def node(self, n, got, elapsed):
        if n == 2:  # the current node uses Wi-Fi: its data is fetched after the trial
            return {"id": n, "state": "waiting"}
        if n not in self.heard or self.heard[n][0] != got:
            self.heard[n] = got, elapsed
        want = tl.TRIAL_S * tl.NODES[n][1] // tl.PER_PACKET[n]
        quiet = got < want and elapsed - self.heard[n][1] >= 3
        return {"id": n, "state": "silent" if quiet else "receiving", "got": got, "want": want}


# ---------------------------------------------------------------- web
class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # otherwise Windows lets a second logger use the same address
    daemon_threads = True

    def __init__(self, recorder, web_port=WEB_PORT, dist=DIST, dev=False):
        super().__init__(("127.0.0.1", web_port), Handler)
        self.recorder, self.dist = recorder, Path(dist).resolve()
        ports = [self.server_port] + ([DEV_PORT] if dev else [])
        self.hosts = {f"{name}:{p}" for name in ("127.0.0.1", "localhost") for p in ports}

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError):  # a page that was closed is not a problem
            super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # the window shows the trials, not the web requests

    # ---- answers
    def answer(self, status, body, kind, **headers):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), value)
        self.end_headers()
        self.wfile.write(body)

    def json(self, status, value):
        self.answer(status, json.dumps(value).encode(), TYPES[".json"], Cache_Control="no-store")

    def own_page(self):
        """Only this program's own page may talk to it, not another website open in the browser."""
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in self.server.hosts and (origin is None or urlsplit(origin).netloc in self.server.hosts)

    def run_command(self, command):
        try:
            result = command()
        except Refused as e:
            return self.json(409, {"error": str(e)})
        except Exception as e:  # for example the disk is full
            traceback.print_exc()
            return self.json(500, {"error": f"The logger had a problem: {e}"})
        self.json(200, result if result is not None else {})

    # ---- requests
    def do_GET(self):
        url = urlsplit(self.path)
        path, recorder = url.path, self.server.recorder
        if not self.own_page():
            self.json(403, {"error": "Not allowed."})
        elif path == "/api/state":
            self.json(200, recorder.state)
        elif path == "/api/units":
            self.run_command(lambda: {"units": recorder.units()})
        elif path == "/api/setup":
            self.run_command(lambda: recorder.setup_options(parse_qs(url.query).get("unit", [""])[0]))
        elif path == "/api/edit":
            self.run_command(lambda: recorder.edit_list(parse_qs(url.query).get("unit", [""])[0]))
        elif path == "/api/events":
            self.events()
        elif path.startswith("/api/"):
            self.json(404, {"error": "Unknown request."})
        else:
            self.page(path)

    def do_POST(self):
        size = self.headers.get("Content-Length", "")
        if not size.isdigit() or int(size) > MAX_BODY:
            return self.json(413, {"error": "The request is too large."})
        body = self.rfile.read(int(size))
        if not self.own_page() or not self.headers.get("Origin"):
            return self.json(403, {"error": "Not allowed."})
        try:
            data = json.loads(body) if self.headers.get_content_type() == "application/json" else None
            if not isinstance(data, dict):
                raise ValueError
        except ValueError:
            return self.json(400, {"error": "The request is not valid."})
        recorder = self.server.recorder
        command = {"/api/trials": recorder.start_trial,
                   "/api/abort": recorder.abort_trial,
                   "/api/setup": lambda: recorder.save_setup(data),
                   "/api/trials/undo": lambda: recorder.undo(data.get("name"), data.get("reason", "")),
                   "/api/trials/refetch": lambda: recorder.refetch(data.get("name")),
                   "/api/check": recorder.check,
                   "/api/acknowledge": recorder.acknowledge,
                   "/api/live": recorder.watch_live,
                   "/api/vibration": lambda: recorder.check_vibration(bool(data.get("on"))),
                   "/api/edit/preview": lambda: recorder.edit_preview(data),
                   "/api/edit/save": lambda: recorder.edit_save(data),
                   "/api/edit/invalidate": lambda: recorder.edit_invalidate(data)}.get(urlsplit(self.path).path)
        if not command:
            return self.json(404, {"error": "Unknown request."})
        self.run_command(command)

    def events(self):
        """The whole state after every change, and a signal in between so the page knows the program still runs."""
        recorder, sent = self.server.recorder, None
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            while True:
                with recorder.changed:
                    recorder.changed.wait_for(lambda: recorder.version != sent, timeout=None if sent is None else SIGNAL_S)
                    new, sent, state = recorder.version != sent, recorder.version, recorder.state
                text = f"event: state\ndata: {json.dumps(state)}\n\n" if new else "event: signal\ndata:\n\n"
                self.wfile.write(text.encode())
                self.wfile.flush()
                threading.Event().wait(0.1)  # several quick changes become one message
        except OSError:
            pass  # the page was closed or reloaded; the trial goes on

    def page(self, path):
        file = (self.server.dist / path.lstrip("/")).resolve()
        if not file.is_relative_to(self.server.dist):
            return self.json(404, {"error": "Not found."})
        if file.is_dir():
            if not path.endswith("/"):
                return self.answer(301, b"", TYPES[".html"], Location=path + "/")
            file /= "index.html"
        if not file.is_file() or file.suffix not in TYPES:
            return self.json(404, {"error": "Not found."})
        self.answer(200, file.read_bytes(), TYPES[file.suffix], Cache_Control="no-cache")


# ---------------------------------------------------------------- start
def settings(base_out, nodes):
    """What run_trial needs, with the terminal logger's defaults. `out` is the unit's folder, set by the setup form."""
    return SimpleNamespace(base_out=str(base_out), out=str(base_out), nodes=nodes, t4a=False, tail=5, current_wait=90)


def simulation(folder, speed=10):
    """A recorder on the pretend receiver, `speed` times faster than real time."""
    from fake_receiver import Clock, FakeReceiver, replacements

    clock = Clock(speed)
    for name, value in replacements(clock).items():
        setattr(tl, name, value)
    port = FakeReceiver(clock, seed=None)
    return Recorder(port, settings(folder, [1, 2, 3, 4]), "simulation", port.rows, port.latest_row)


def real(port_name, folder, nodes):
    """A recorder on the real receiver. If the port cannot be opened it starts anyway and says so."""
    if 2 in nodes and not (tl.HERE / "supabase_secrets.json").exists():
        raise SystemExit("supabase_secrets.json is missing (copy supabase_secrets.example.json)")
    problem = None
    why = None
    if nodes == [2]:  # the Wi-Fi node needs no receiver
        port = tl.NoPort()
    else:
        import serial  # pyserial

        port = serial.Serial(baudrate=115200, timeout=0.2)
        port.port = port_name
        try:
            port.open()
            time.sleep(Recorder.settle_s)
        except OSError as e:
            why = e
            problem = (f"The receiver was not found on {port_name}. Plug it in, "
                       "or close the program using the port (for example the terminal logger).")
    recorder = Recorder(port, settings(folder, nodes), "real", tl.fetch_rows, tl.fetch_latest)
    if problem:
        print(problem)
        recorder.lose(why)
        recorder.update(message=problem)
    return recorder


def run(recorder, web_port=WEB_PORT, dev=False, browser=True):
    """Show the page until Ctrl+C. Whatever happens, a running trial is stopped and saved first."""
    try:
        try:
            server = Server(recorder, web_port, dev=dev)
        except OSError:
            raise SystemExit(f"Port {web_port} is in use. Is the logger page already running?")
        with server:
            url = f"http://127.0.0.1:{DEV_PORT if dev else server.server_port}/logger/"
            kept = "simulation, nothing is kept" if recorder.state["mode"] == "simulation" else f"data in {recorder.args.base_out}"
            print(f"Trial logger ({kept}): {url}\nKeep this window open. Ctrl+C = quit.")
            if browser:
                webbrowser.open(url)
            server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping. A running trial is stopped and saved first.")
    finally:
        recorder.close()


def act_out(port):
    """In a simulation, typing unplug or plug in this window pulls or replaces the pretend cable."""
    def listen():
        while typed := os.read(0, 100):  # not sys.stdin: a thread blocked in it upsets Python on exit
            word = typed.decode(errors="replace").strip().lower()
            if word in ("unplug", "plug"):
                getattr(port, word)()
                print(f"Pretend receiver: {word}ged.")

    threading.Thread(target=listen, daemon=True).start()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="COM11", help="receiver's COM port")
    ap.add_argument("--out", help="data folder (default: experiment/data)")
    ap.add_argument("--nodes", type=int, nargs="+", default=[1, 2, 3, 4], choices=[1, 2, 3, 4])
    ap.add_argument("--simulate", action="store_true", help="pretend receiver, 10 times faster; nothing is kept")
    ap.add_argument("--web-port", type=int, default=WEB_PORT, help="address of the page")
    ap.add_argument("--no-browser", action="store_true", help="do not open the page")
    ap.add_argument("--dev", action="store_true", help=f"also accept the page from Vite (port {DEV_PORT})")
    args = ap.parse_args()
    if args.simulate and args.out:
        ap.error("--simulate keeps nothing, so it cannot be used with --out")
    if not args.dev and not (DIST / "logger" / "index.html").exists():
        ap.error(f"the page is not built yet. Run: {BUILD}")
    options = {"web_port": args.web_port, "dev": args.dev, "browser": not args.no_browser}
    if args.simulate:
        with tempfile.TemporaryDirectory() as folder:
            recorder = simulation(folder)
            act_out(recorder.port)
            print("Type unplug or plug and Enter here to act out the receiver's cable.")
            run(recorder, **options)
    else:
        run(real(args.port, args.out or ROOT / "experiment" / "data", args.nodes), **options)


if __name__ == "__main__":
    main()
