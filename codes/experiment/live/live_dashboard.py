"""Sends one real unit live to the dashboard on the internet.
Plan: documents/plans/2026-12-25_real_live_dashboard.md

    python codes/experiment/live/live_dashboard.py --unit S106-1
    python codes/experiment/live/live_dashboard.py --unit S106-1 --port COM11 --nodes 1 3 4

nodes -> receiver -> USB -> this program -> Supabase -> dashboard. Stop with Ctrl+C.
Close the trial logger first: only one program can use the receiver. Nothing is saved on the laptop,
so record the trials of the thesis with the trial logger, not with this.
"""
import argparse
import json
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for folder in ("logger", "features", "demo"):
    sys.path.insert(0, str(HERE.parent / folder))
import trial_logger as tl  # noqa: E402
from extract_features import FEATURE_COLUMNS as FEATURES  # noqa: E402
from extract_features import Skip, linear, load_config, mean_std, slope, spectrum, vibration_features  # noqa: E402

REAL = ROOT / "experiment" / "features"
SECRETS = HERE / "supabase_secrets.json"
GROUPS = {"ambient": slice(0, 4), "thermal": slice(4, 12), "current": slice(12, 15),
          "vibration": slice(15, 18), "airflow": slice(18, 20)}
READINGS = ["room_temp", "humidity", "inlet_temp", "outlet_temp", "coil_temp", "current_amps", "vibration", "air_speed"]
READING_WAIT = 3    # seconds a reading waits for late packets
WINDOW_WAIT = 8     # and a window
START_WAIT = 2      # seconds after a recording for its last packets; the next START empties the nodes' queues
MINUTE_SPAN = 80    # six windows make a score only when they lie this close together, in seconds
JOIN_S = 30         # an alert that comes back within this time is the same alert
NO_SCORE_S = 90     # an alert ends when there was no score for this long


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def refused(e):
    said = e.read().decode("utf-8", "replace")[:300]
    if "simulated" in said:
        return "The database is older than this program. Run supabase_setup.sql again in the SQL Editor."
    return f"Supabase refused the connection: {e.code} {said}"


def number(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 5)


# ---------------------------------------------------------------- the database
class Supabase:
    """Writes rows in the background and in order. Without internet the rows wait here and are sent later."""
    KEYS = {"readings": "unit_id,measured_at", "windows": "unit_id,started_at", "scores": "window_id,model_id", "spectra": "unit_id"}  # others: id

    def __init__(self, url, key, limit=20_000):
        self.url, self.key = url.rstrip("/"), key
        self.rows, self.limit, self.problem = deque(), limit, None
        self.changed, self.stopping = threading.Condition(), False

    @classmethod
    def from_file(cls, path=SECRETS):
        if not path.exists():
            raise SystemExit(f"{path.name} is missing. Copy supabase_secrets.example.json, rename it, and fill in the NEW project.")
        try:
            cfg = json.loads(path.read_text())
            url, key = cfg["url"], cfg["secret_key"]
        except (ValueError, KeyError):
            raise SystemExit(f"{path.name} must hold url and secret_key, like supabase_secrets.example.json.")
        if key.startswith("sb_publishable_"):
            raise SystemExit(f"{path.name} holds the publishable key. This program needs the secret key (sb_secret_...).")
        return cls(url, key)

    def request(self, method, path, body=None, prefer="return=minimal"):
        headers = {"apikey": self.key, "Content-Type": "application/json", "Prefer": prefer}
        if self.key.startswith("eyJ"):  # old-style service_role key
            headers["Authorization"] = "Bearer " + self.key
        data = None if body is None else json.dumps(body, allow_nan=False).encode()
        call = urllib.request.Request(f"{self.url}/rest/v1/{path}", data, headers, method=method)
        with urllib.request.urlopen(call, timeout=10) as r:
            answer = r.read()
        return json.loads(answer) if answer else None

    def put(self, table, rows):
        with self.changed:
            self.rows.extend((table, r) for r in rows)
            while len(self.rows) > self.limit:  # hours without internet: the oldest go first
                self.rows.popleft()
            self.changed.notify()

    def save(self, table, rows):
        """Adds rows, or replaces the ones that are already there."""
        self.request("POST", f"{table}?on_conflict={self.KEYS.get(table, 'id')}", rows, "resolution=merge-duplicates,return=minimal")

    def save_models(self, models, healthy):
        self.save("models", models)
        for f in healthy:
            self.request("PATCH", f"features?name=eq.{f['name']}", {k: v for k, v in f.items() if k != "name"})

    def check_unit(self, unit):
        if not self.request("GET", f"units?select=id&id=eq.{urllib.request.quote(unit, safe='')}"):
            raise SystemExit(f"Unit {unit} is not in the database. Add it to the units table first (see supabase_setup.sql).")

    def send_next(self):
        """Sends the oldest rows that go to the same table. Returns how many; they stay here when it fails."""
        with self.changed:
            batch = []
            for table, row in self.rows:
                if len(batch) == 200 or table != self.rows[0][0]:
                    break
                batch.append(row)
            table = self.rows[0][0] if batch else None
        if not batch:
            return 0
        # the same alert may wait here twice, and one request must not hold a row twice
        # the same holds for a unit's spectrum, of which only the newest is kept
        one = {"alerts": "id", "spectra": "unit_id"}.get(table)
        self.save(table, list({r[one]: r for r in batch}.values()) if one else batch)
        with self.changed:
            for _ in batch:
                self.rows.popleft()
        return len(batch)

    def run(self):
        while True:
            with self.changed:
                self.changed.wait_for(lambda: self.rows or self.stopping, 5)
                if self.stopping and not self.rows:
                    return
            try:
                self.send_next()
                if self.problem:
                    print("  Internet: sending again.")
                self.problem = None
            except urllib.error.HTTPError as e:  # the database refused it; trying the same rows again does not help
                print(f"  Supabase refused {self.rows[0][0]}: {e.code} {e.read().decode('utf-8', 'replace')[:300]}")
                if e.code < 500 and e.code not in (401, 403, 408, 429):
                    with self.changed:
                        table = self.rows[0][0]
                        while self.rows and self.rows[0][0] == table:
                            self.rows.popleft()
                elif self.stopping:
                    return
                time.sleep(2)
            except OSError as e:
                if not self.problem:
                    print(f"  Internet: not sending ({e}). The rows wait and are sent later.")
                self.problem = str(e)
                if self.stopping:
                    return
                time.sleep(2)

    def start(self):
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def stop(self, wait_s=15):
        with self.changed:
            self.stopping = True
            self.changed.notify()
        self.thread.join(wait_s)


# ---------------------------------------------------------------- the current node, which has its own Supabase project
class CurrentNode:
    def __init__(self, fetch=tl.fetch_rows):
        self.fetch, self.streams, self.last, self.problem = fetch, {}, None, None
        self.lock = threading.Lock()

    def poll(self, now_ms):
        since = max(self.last or 0, now_ms - 60_000) - 6000
        rows = self.fetch(int(since), int(now_ms))
        with self.lock:
            for r in rows:
                stream, n = self.streams.setdefault(r["boot_id"], {}), len(r["samples"])
                for i, v in enumerate(r["samples"]):
                    stream[r["seq"] * n + i] = (r["t_first_utc_ms"] + i * 100, np.nan if v is None else float(v))
            for boot, stream in list(self.streams.items()):
                self.streams[boot] = {g: s for g, s in stream.items() if s[0] > now_ms - 180_000}
                if not self.streams[boot]:
                    del self.streams[boot]
        self.last = now_ms

    def samples(self, start_ms, n):
        """n readings in a row from start_ms on, or None when they are not all there."""
        with self.lock:
            for stream in self.streams.values():
                first = min((g for g, (t, _) in stream.items() if start_ms <= t < start_ms + 100), default=None)
                if first is not None and all(g in stream for g in range(first, first + n)):
                    return np.array([stream[g][1] for g in range(first, first + n)])
        return None

    def run(self, now_ms):
        while True:
            try:
                self.poll(now_ms())
                self.problem = None
            except (OSError, ValueError, KeyError) as e:
                if not self.problem:
                    print(f"  Current node: its readings cannot be fetched ({e}).")
                self.problem = str(e)
            time.sleep(1)


# ---------------------------------------------------------------- one recording of 60 s
class Recording:
    """The packets of one START, turned into readings (every second) and windows (every 10 s)."""

    def __init__(self, trial, start_ms, cfg, current=None):
        self.trial, self.start_ms, self.cfg, self.current = trial, start_ms, cfg, current
        self.packets, self.seconds, self.windows = {}, 0, 0

    def add(self, packet):
        self.packets[packet["node"], packet["seq"]] = packet

    def nodes(self):
        return {n for n, _ in self.packets}

    def finished(self):
        """Every packet of every node that sends is here."""
        return bool(self.packets) and all((n, seq) in self.packets for n in self.nodes()
                                          for seq in range(tl.TRIAL_S * tl.NODES[n][1] // tl.PER_PACKET[n]))

    def samples(self, node, second, seconds):
        """(samples x columns) or None when some are missing, as in extract_features.py."""
        rate, per = tl.NODES[node][1], tl.PER_PACKET[node]
        a, b = second * rate, (second + seconds) * rate
        found = [self.packets.get((node, seq)) for seq in range(a // per, -(-b // per))]
        if any(p is None for p in found):
            return None
        rows = np.array([s for p in found for s in p["samples"]], float)
        return rows[a - a // per * per:][:b - a]

    def probes(self, from_ms, to_ms):
        """{inlet, outlet, coil: calibrated readings}, or None without a reading."""
        rows = np.array([r[1:] for r in tl.probes_from_packets(self.packets) if from_ms <= r[0] < to_ms], float)
        if not len(rows):
            return None
        return {role: linear(rows[:, "ABC".index(letter)], self.cfg, f"probe_{letter}")
                for role, letter in self.cfg["probe_roles"].items()}

    def amps(self, second, seconds):
        values = self.current.samples(self.start_ms + second * 1000, seconds * 10) if self.current else None
        return None if values is None else linear(values, self.cfg, "current")

    def ms2(self, counts):
        v = self.cfg["vibration"]
        return counts / v["counts_per_g"] * v["g"] - [v["offsets_ms2"][a] for a in ("ax", "ay", "az")]

    def spectrum(self, w):
        """The vibration spectrum of window w, 0.1 to 50 Hz, or None without all its samples. Only for the page."""
        shake = self.samples(3, w * 10, 10)
        return None if shake is None else [round(float(a), 5) for a in spectrum(self.ms2(shake), 100, 1000)]

    def reading(self, s):
        """The means of second s; NaN for a sensor that sent nothing."""
        out = dict.fromkeys(READINGS, np.nan)
        room, shake, air, amps = self.samples(1, s, 1), self.samples(3, s, 1), self.samples(4, s, 1), self.amps(s, 1)
        probes = self.probes((s - 1) * 1000, (s + 1) * 1000)
        if room is not None:
            out["room_temp"] = linear(room[:, 0], self.cfg, "temperature").mean()
            out["humidity"] = linear(room[:, 1], self.cfg, "rh").mean()
        if probes:
            for role in ("inlet", "outlet", "coil"):
                out[f"{role}_temp"] = probes[role][-1]
        if amps is not None and np.isfinite(amps).any():
            out["current_amps"] = np.nanmean(amps)
        if shake is not None:
            xyz = self.ms2(shake)
            out["vibration"] = np.sqrt(((xyz - xyz.mean(axis=0)) ** 2).mean(axis=0).sum())
        if air is not None:
            out["air_speed"] = linear(air[:, 0], self.cfg, "airflow").mean()
        return out

    def features(self, w):
        """The 20 features of window w, with the functions of extract_features.py; NaN where a sensor is not complete."""
        a, row = w * 10, dict.fromkeys(FEATURES, np.nan)

        def fill(names, make):
            try:
                row.update(zip(names, make()))
            except Skip:
                pass

        room, shake, air, amps = self.samples(1, a, 10), self.samples(3, a, 10), self.samples(4, a, 10), self.amps(a, 10)
        probes = self.probes(a * 1000, (a + 10) * 1000)
        if room is not None:
            fill(FEATURES[0:2], lambda: mean_std(linear(room[:, 0], self.cfg, "temperature"), "ambient temperature"))
            fill(FEATURES[2:4], lambda: mean_std(linear(room[:, 1], self.cfg, "rh"), "RH"))
        if room is not None and probes:
            fill(FEATURES[4:6], lambda: mean_std(probes["inlet"], "inlet temperature"))
            fill(FEATURES[6:8], lambda: mean_std(probes["outlet"], "outlet temperature"))
            fill(FEATURES[8:10], lambda: mean_std(probes["coil"], "coil temperature"))
            fill(FEATURES[10:12], lambda: mean_std(probes["inlet"] - probes["outlet"], "delta T"))
        if amps is not None:
            fill(FEATURES[12:15], lambda: (*mean_std(amps, "current"), slope(amps, 10)))
        if shake is not None:
            fill(FEATURES[15:18], lambda: vibration_features(self.ms2(shake), 100))
        if air is not None:
            fill(FEATURES[18:20], lambda: mean_std(linear(air[:, 0], self.cfg, "airflow"), "airflow"))
        return row

    def ready_readings(self, age_s):
        """The seconds that are complete, or waited long enough."""
        while self.seconds < tl.TRIAL_S and age_s >= self.seconds + 1:
            row = self.reading(self.seconds)
            if any(np.isnan(v) for v in row.values()) and age_s < self.seconds + 1 + READING_WAIT:
                return
            self.seconds += 1
            yield self.start_ms + (self.seconds - 1) * 1000, row

    def ready_windows(self, age_s):
        while self.windows < 6 and age_s >= (self.windows + 1) * 10:
            row = self.features(self.windows)
            if any(np.isnan(v) for v in row.values()) and age_s < (self.windows + 1) * 10 + WINDOW_WAIT:
                return
            self.windows += 1
            yield self.start_ms + (self.windows - 1) * 10_000, row


# ---------------------------------------------------------------- the models
class Scores:
    """Window scores, the score of a minute (median of six windows, as in the study), and alerts."""

    def __init__(self, scorer, unit):
        self.scorer, self.unit = scorer, unit
        self.last = deque(maxlen=6)  # (start_ms, scores, features)
        self.alerts = {}             # model id: newest alert

    @staticmethod
    def load(source=REAL):
        """The four models trained on real healthy data, or None. Models of synthetic data are never used here."""
        if "synthetic" in Path(source).parts:
            raise SystemExit("The synthetic models must not score a real unit.")
        names = ("autoencoder", "gmm", "ocsvm", "iforest")
        files = [Path(source) / "H2" / "original" / f"C_{n}_{part}" for n in names for part in ("model.joblib", "rates.csv", "insample.csv")]
        if not all(f.exists() for f in files):
            return None
        from demo_server import Scorer
        return Scorer(source)

    @staticmethod
    def tables(scorer, source=REAL, simulated=False):
        """The rows of `models`, and the healthy values in `features`."""
        from demo_server import NAMES
        models = [{"id": i, "name": label, "lowest_healthy": low, "alert_limit": limit,
                   "simulated": simulated, "trained_at": iso((Path(source) / "H2" / "original" / f"C_{name}_model.joblib").stat().st_mtime * 1000)}
                  for i, ((name, label), (_, _, _, low, limit)) in enumerate(zip(NAMES.items(), scorer.parts), 1)]
        trials = pd.read_csv(Path(source) / "healthy_windows.csv")[FEATURES].to_numpy(float).reshape(-1, 6, len(FEATURES)).mean(axis=1)
        usual = np.quantile(trials, [0.025, 0.975], axis=0)
        healthy = [{"name": f, "healthy_mean": float(scorer.mean[i]), "healthy_sd": float(scorer.sd[i]),
                    "usual_low": float(usual[0, i]), "usual_high": float(usual[1, i])} for i, f in enumerate(FEATURES)]
        return models, healthy

    def group(self):
        """The sensor group furthest from the healthy average over the last six windows."""
        z = (np.mean([f for _, _, f in self.last], axis=0) - self.scorer.mean) / self.scorer.sd
        return max(GROUPS, key=lambda g: np.sqrt((z[GROUPS[g]] ** 2).mean()))

    def add(self, start_ms, window_id, features):
        """Returns (rows for scores, rows for alerts) of one window."""
        x = np.array([[features[f] for f in FEATURES]], float)
        if np.isnan(x).any():
            return [], self.quiet(start_ms)
        one = np.array([float(m.score(model, inputs(x))[0]) for m, inputs, model, _, _ in self.scorer.parts])
        self.last.append((start_ms, one, x[0]))
        whole = len(self.last) == 6 and self.last[-1][0] - self.last[0][0] <= MINUTE_SPAN * 1000
        minute = np.median([s for _, s, _ in self.last], axis=0) if whole else [None] * len(one)
        rows = [{"window_id": window_id, "model_id": i, "window_score": number(a), "minute_score": number(b)}
                for i, (a, b) in enumerate(zip(one, minute), 1)]
        return rows, self.watch(start_ms + 10_000, minute) if whole else []

    def watch(self, now_ms, minute):
        changed = []
        for i, (score, part) in enumerate(zip(minute, self.scorer.parts), 1):
            alert = self.alerts.get(i)
            if score > part[4]:
                if alert is None or (alert["ended_at"] and now_ms - alert["ended_ms"] > JOIN_S * 1000):
                    alert = self.alerts[i] = {"id": str(uuid.uuid4()), "unit_id": self.unit, "model_id": i, "sensor_group": self.group(),
                                              "started_at": iso(now_ms), "ended_at": None, "highest_score": -np.inf}
                elif not alert["ended_at"] and score <= alert["highest_score"]:
                    alert["seen_ms"] = now_ms
                    continue
                if score > alert["highest_score"]:
                    alert.update(highest_score=number(score), sensor_group=self.group())
                alert.update(ended_at=None, seen_ms=now_ms)
                changed.append(alert)
            elif alert and not alert["ended_at"]:
                changed.append(self.end(alert, now_ms))
        return [self.row(a) for a in changed]

    def end(self, alert, now_ms):
        alert.update(ended_at=iso(now_ms), ended_ms=now_ms)
        return alert

    def quiet(self, now_ms, wait_s=NO_SCORE_S):
        """Ends alerts that have had no score for a while, at the time of their last score."""
        return [self.row(self.end(a, a["seen_ms"])) for a in self.alerts.values()
                if not a["ended_at"] and now_ms - a["seen_ms"] >= wait_s * 1000]

    @staticmethod
    def row(alert):
        return {k: v for k, v in alert.items() if k not in ("ended_ms", "seen_ms")}


# ---------------------------------------------------------------- the program
class Live:
    def __init__(self, unit, port, put, cfg, scores=None, current=None, nodes=(1, 2, 3, 4), clock=time.monotonic, now_ms=None):
        self.unit, self.port, self.put, self.cfg, self.scores, self.current = unit, port, put, cfg, scores, current
        self.nodes, self.clock, self.now_ms = set(nodes), clock, now_ms or (lambda: time.time() * 1000)
        self.recordings, self.began, self.trial = [], None, 0

    def start_recording(self):
        """Another START: the nodes record the next 60 s."""
        self.trial = max(int(self.now_ms() / 1000) % 60000, 1) if not self.trial else self.trial % 60000 + 1
        self.port.write(f"s {self.trial}\n".encode())
        self.began = self.clock()
        self.recordings = [*self.recordings[-1:], Recording(self.trial, round(self.now_ms()), self.cfg, self.current)]

    def step(self):
        """Reads one line from the receiver and sends what is ready. Raises OSError when the cable is out."""
        age = None if self.began is None else self.clock() - self.began
        if age is None or (age >= tl.TRIAL_S and (self.recordings[-1].finished() or age >= tl.TRIAL_S + START_WAIT)):
            self.start_recording()
        line = self.port.readline().decode("ascii", "replace").strip()
        if line.startswith("ERR"):
            print("  Receiver:", line)
        packet = tl.parse_data_line(line)
        if packet and packet["node"] in self.nodes:
            for r in self.recordings:
                if r.trial == packet["trial"]:
                    r.add(packet)
        for r in self.recordings:
            self.send(r, (self.now_ms() - r.start_ms) / 1000)

    def send(self, recording, age_s):
        for ms, row in recording.ready_readings(age_s):
            if any(np.isfinite(v) for v in row.values()):
                self.put("readings", [{"unit_id": self.unit, "measured_at": iso(ms), **{k: number(v) for k, v in row.items()}}])
        for ms, row in recording.ready_windows(age_s):
            missing = [g for g, part in GROUPS.items() if any(np.isnan(row[f]) for f in FEATURES[part])]
            if len(missing) == len(GROUPS):
                print(f"  {datetime.fromtimestamp(ms / 1000):%H:%M:%S}  no data from any node")
                continue
            window = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{self.unit}/{ms}"))
            self.put("windows", [{"id": window, "unit_id": self.unit, "started_at": iso(ms), **{k: number(v) for k, v in row.items()}}])
            amp = recording.spectrum((ms - recording.start_ms) // 10_000)
            if amp:
                self.put("spectra", [{"unit_id": self.unit, "measured_at": iso(ms), "amp": amp}])
            scores, alerts = self.scores.add(ms, window, row) if self.scores else ([], [])
            if scores:
                self.put("scores", scores)
            if alerts:
                self.put("alerts", alerts)
            print(f"  {datetime.fromtimestamp(ms / 1000):%H:%M:%S}  10 s sent" + (f", nothing complete from: {', '.join(missing)}" if missing else "")
                  + ("" if scores or not self.scores else ", no score"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--unit", required=True, help="the aircon the nodes are on, for example S106-1")
    ap.add_argument("--port", default="COM11", help="receiver's COM port")
    ap.add_argument("--nodes", type=int, nargs="+", default=[1, 2, 3, 4], choices=[1, 2, 3, 4],
                    help="1 ambient, 2 current, 3 vibration, 4 airflow; leave out the ones that are not there")
    args = ap.parse_args()

    base = Supabase.from_file()
    try:
        base.check_unit(args.unit)
        if base.request("GET", "readings?select=unit_id&simulated=eq.true&limit=1"):
            raise SystemExit("The dashboard still holds simulated data. Delete it first: dashboard, Setup, Reset data.")
        scorer = Scores.load()
        if scorer:
            base.save_models(*Scores.tables(scorer))
        # alerts left open by a run that was cut off
        base.request("PATCH", f"alerts?unit_id=eq.{args.unit}&ended_at=is.null", {"ended_at": iso(time.time() * 1000)})
    except urllib.error.HTTPError as e:
        raise SystemExit(refused(e))
    except OSError as e:
        raise SystemExit(f"Supabase cannot be reached: {e}")

    offset = tl.ntp_offset_ms()
    if offset is None:
        print("  Internet time cannot be reached; using the laptop's clock.")
    now_ms = lambda: time.time() * 1000 + (offset or 0)  # noqa: E731
    current = None
    if 2 in args.nodes and (tl.HERE / "supabase_secrets.json").exists():
        current = CurrentNode()
        threading.Thread(target=current.run, args=(now_ms,), daemon=True).start()
    elif 2 in args.nodes:
        print("  No current readings: logger/supabase_secrets.json is missing.")

    import serial  # pyserial
    try:
        port = serial.Serial(args.port, 115200, timeout=0.2)
    except serial.SerialException as e:
        raise SystemExit(f"The receiver on {args.port} cannot be opened. Close the trial logger and the Serial Monitor. ({e})")
    print(f"{args.unit} is live. " + ("Four models score it." if scorer else "Readings only: there are no models of real healthy data yet.")
          + " Stop with Ctrl+C.")
    scores = Scores(scorer, args.unit) if scorer else None
    base.start()
    time.sleep(2)  # the board may restart when the port opens
    live = Live(args.unit, port, base.put, load_config(HERE.parent / "features" / "calibration.json"), scores, current, args.nodes, now_ms=now_ms)
    try:
        while True:
            try:
                live.step()
            except OSError as e:
                print(f"  The receiver is gone ({e}). Plug it in again.")
                port.close()
                while not port.is_open:
                    time.sleep(2)
                    try:
                        port.open()
                    except OSError:
                        pass
                time.sleep(2)
                live.began = None  # a new START
                print("  The receiver is back.")
    except KeyboardInterrupt:
        print("\nStopping...")
        try:
            port.write(b"a\n")  # the nodes stop recording
        except OSError:
            pass
        if scores:
            base.put("alerts", scores.quiet(now_ms(), 0))
        base.stop()
        print(f"Stopped. {len(base.rows)} rows could not be sent." if base.rows else "Stopped. Everything was sent.")


if __name__ == "__main__":
    main()
