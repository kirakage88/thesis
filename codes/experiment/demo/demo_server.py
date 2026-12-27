"""Demo for the defense: every unit gets simulated data each second, scored by the four H2 models.
Plan: documents/plans/2026-12-25_backend_demo_mode_supabase.md

    python codes/experiment/demo/demo_server.py

Opens the controls (/demo/) and the dashboard (/dashboard/?demo). Only this computer can reach them.
NOT REAL DATA. The disturbances are chosen by us, so the demo shows how the system works, not that it detects faults.
"""
import argparse
import json
import sys
import threading
import time
import urllib.request
import webbrowser
from collections import deque
from pathlib import Path
from urllib.parse import urlsplit

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for folder in ("codes/hypothesis/H2", "codes/experiment/logger", "codes/experiment/features"):
    sys.path.insert(0, str(ROOT / folder))
from extract_features import FEATURE_COLUMNS as FEATURES  # noqa: E402
from logger_server import BUILD, DEV_PORT, DIST, MAX_BODY, Handler, Refused, Server  # noqa: E402
from models import MODELS  # noqa: E402

PORT = 8766
SOURCE = ROOT / "experiment" / "features" / "synthetic"
NAMES = {"autoencoder": "Autoencoder", "gmm": "Gaussian Mixture", "ocsvm": "One-Class SVM", "iforest": "Isolation Forest"}
UNITS = ["S104-1", "S105-1", "S106-1", "S107-1", "S205-1", "E101-1", "E102-1", "E103-1", "E103-2",
         "E204-1", "E204-2", "E204-3", "E204-4", "E204-5", "E204-6", "E204-7"]
GROUPS = {"ambient": slice(0, 4), "thermal": slice(4, 12), "current": slice(12, 15),
          "vibration": slice(15, 18), "airflow": slice(18, 20)}
COL = {name: i for i, name in enumerate(FEATURES)}
# What a click does: healthy SDs added to each feature. Tuned so that the score passes the limit.
# For airflow alone, Isolation Forest stays just below it for most units; that is how the model behaves, so it is left so.
EFFECTS = {
    "ambient": {"ambient_temp_mean": 4, "ambient_temp_std": 4, "ambient_rh_mean": 4, "ambient_rh_std": 4},
    "thermal": {"outlet_temp_mean": 4.5, "outlet_temp_std": 4.5, "coil_temp_mean": 4.5, "coil_temp_std": 4.5},
    "current": {"current_mean": -4.5, "current_std": 4.5, "current_slope": 4.5},
    "vibration": {"vib_rms": 5, "vib_kurtosis": 5, "vib_peak_freq": -5},
    "airflow": {"airflow_mean": 5, "airflow_std": 5},
}
RAMP_S = 10      # a disturbance builds up, and fades, over this time
WINDOW_S = 10    # one window score covers this time; six separate ones make the score of a trial
TRACE_S = 180    # scores kept for the chart
JOIN_S = 15      # an alert that returns within this time is the same alert
NOISE = 0.6      # share of the healthy change inside a trial; with all of it the GMM gives a few false alarms an hour
PAST = 19        # earlier trials shown before the one going on now

# The readings and figures the dashboard shows, in the order that src/dashboard/live.ts expects.
READINGS = [("ambient_temp", 1), ("ambient_rh", 1), ("inlet_temp", 1), ("outlet_temp", 1), ("coil_temp", 1),
            ("current", 1), ("vib_rms", 0), ("airflow", 1)]
FIGURES = ["ambient_temp_mean", "ambient_rh_mean", "inlet_temp_mean", "outlet_temp_mean", "coil_temp_mean", "delta_t_mean",
           "current_mean", "current_std", "current_slope", "vib_rms", "vib_kurtosis", "vib_peak_freq",
           "airflow_mean", "airflow_std"]
FIGURE_COLS = [COL[f] for f in FIGURES]
AT_LEAST_0 = [i for f, i in COL.items() if f.endswith("_std") or f in ("airflow_mean", "current_mean", "vib_rms", "vib_peak_freq")]


class Scorer:
    """The four models saved by h2.py, on one scale: 0 is the lowest healthy trial, 1 is the model's own limit."""

    def __init__(self, source=SOURCE):
        self.parts = []
        for name in NAMES:
            inputs, model = joblib.load(source / "H2" / "original" / f"C_{name}_model.joblib")
            limit = float(pd.read_csv(source / "H2" / "original" / f"C_{name}_rates.csv").tau95[0])
            lowest = float(pd.read_csv(source / "H2" / "original" / f"C_{name}_insample.csv").score.min())
            self.parts.append((MODELS[name], inputs, model, lowest, limit))
        self.mean, self.sd = self.parts[0][1].mean, self.parts[0][1].sd

    def __call__(self, windows):
        """(n x 20) -> (n x 4)"""
        return np.stack([(m.score(model, inputs(windows)) - low) / (limit - low)
                         for m, inputs, model, low, limit in self.parts], axis=1)


def tidy(x):
    """Keeps features possible: inlet - outlet follows the two temperatures, and spreads are not negative."""
    x[..., COL["delta_t_mean"]] = x[..., COL["inlet_temp_mean"]] - x[..., COL["outlet_temp_mean"]]
    x[..., AT_LEAST_0] = np.maximum(x[..., AT_LEAST_0], 0)
    x[..., COL["ambient_rh_mean"]] = np.clip(x[..., COL["ambient_rh_mean"]], 0, 100)
    return x


def rounded(values, digits=3):
    return np.round(np.asarray(values, float), digits).tolist()


class Demo:
    """All units at one moment. advance() moves them on by whole seconds; nothing here looks at the clock."""

    def __init__(self, source=SOURCE, seed=None, now=None, scorer=None):
        self.rng = np.random.default_rng(seed)
        self.score = scorer or Scorer(source)
        self.changed = threading.Condition()
        healthy = pd.read_csv(source / "healthy_windows.csv")
        trials = healthy[FEATURES].to_numpy(float).reshape(-1, 6, len(FEATURES))
        means = trials.mean(axis=1)
        self.usual = np.quantile(means, [0.025, 0.975], axis=0)[:, FIGURE_COLS].T
        # How windows differ inside a healthy trial, without the few trials that had a spike.
        rest = trials - means[:, None]
        size = np.abs(rest / rest.std(axis=(0, 1))).max(axis=(1, 2))
        self.noise = NOISE * rest[size < 3].reshape(-1, len(FEATURES))
        # Each unit starts from a trial of another healthy unit: of twenty, the one whose scores, with the noise added,
        # reach about 0.35. So every unit is clearly normal, and its line still moves.
        owner = healthy.unit_id.to_numpy()[::6]
        some = pd.Series(range(len(means))).groupby(owner).sample(20, random_state=self.rng.integers(2**31)).to_numpy()
        tries = tidy(means[some][:, None] + self.noise[self.rng.integers(len(self.noise), size=(len(some), 40))])
        high = np.quantile(self.score(tries.reshape(-1, len(FEATURES))).reshape(len(some), 40, -1), 0.9, axis=1).max(axis=1)
        miss = pd.Series(abs(high - 0.35), index=some)
        self.base = means[miss[miss.groupby(owner[some]).idxmin()].sort_values().index[:len(UNITS)]]

        n = len(UNITS)
        self.effect = np.zeros((len(GROUPS), len(FEATURES)))
        for g, group in enumerate(GROUPS):
            for feature, amount in EFFECTS[group].items():
                self.effect[g, COL[feature]] = amount * self.score.sd[COL[feature]]
        self.on = np.zeros((n, len(GROUPS)), bool)
        self.strength = np.zeros((n, len(GROUPS)))
        self.since = np.zeros((n, len(GROUPS)))
        self.recent = deque([self.strength.copy()] * WINDOW_S, maxlen=WINDOW_S)
        self.step = 0
        self.before, self.after = self.draw(), self.draw()
        self.windows = deque(maxlen=6 * WINDOW_S)   # features, one entry a second
        self.raw = deque(maxlen=6 * WINDOW_S)       # score of the last 10 s
        self.trace = deque(maxlen=TRACE_S)          # (score of the trial, score of the last 10 s)
        self.readings = deque(maxlen=60)
        self.alerts, self.next_alert = [], 1
        self.now = time.time() if now is None else now

        past = tidy(self.base[:, None, None] + self.noise[self.rng.integers(len(self.noise), size=(n, PAST, 6))])
        scores = self.score(past.reshape(-1, len(FEATURES))).reshape(n, PAST, 6, -1)
        self.past = {u: {"f": rounded(past[i].mean(axis=1)[:, FIGURE_COLS]), "s": rounded(np.maximum(np.median(scores[i], axis=1), 0))}
                     for i, u in enumerate(UNITS)}
        self.now -= TRACE_S + 6 * WINDOW_S
        self.advance(TRACE_S + 6 * WINDOW_S)

    def draw(self):
        return self.noise[self.rng.integers(len(self.noise), size=len(UNITS))]

    def advance(self, seconds=1):
        with self.changed:
            made = [self.second() for _ in range(seconds)]
            scores = self.score(np.concatenate(made)).reshape(seconds, len(UNITS), -1)
            for windows, raw in zip(made, scores):
                self.now += 1
                self.windows.append(windows)
                self.raw.append(raw)
                if len(self.raw) == self.raw.maxlen:
                    main = np.median(np.stack([self.raw[-1 - WINDOW_S * k] for k in range(6)]), axis=0)
                    self.trace.append((np.maximum(main, 0), np.maximum(raw, 0)))
                    self.watch(main)
            self.changed.notify_all()

    def second(self):
        """The features of the 10 s that end now, and this second's readings."""
        part = self.step % WINDOW_S
        if part == 0:
            self.before, self.after = self.after, self.draw()
        self.step += 1
        angle = np.pi / 2 * part / WINDOW_S  # slides from one healthy window to another without changing the spread
        healthy = self.base + np.cos(angle) * self.before + np.sin(angle) * self.after
        self.strength = np.clip(self.strength + np.where(self.on, 1, -1) / RAMP_S, 0, 1)
        self.since = np.where(self.on, self.since + 1, 0)
        self.recent.append(self.strength)

        moment = tidy(healthy + self.strength @ self.effect)
        noise = self.rng.normal(size=(len(UNITS), len(READINGS)))
        self.readings.append(np.stack([
            moment[:, COL[name + "_mean"]] + moment[:, COL[name + "_std"]] * noise[:, k] if spread
            else moment[:, COL[name]] * (1 + 0.05 * noise[:, k]) for k, (name, spread) in enumerate(READINGS)], axis=1).clip(0))
        return tidy(healthy + np.mean(self.recent, axis=0) @ self.effect)

    def distance(self):
        """How far each group is from the healthy average over the last 60 s, in SD."""
        z = (np.mean(self.windows, axis=0) - self.score.mean) / self.score.sd
        return np.stack([np.sqrt((z[:, part] ** 2).mean(axis=1)) for part in GROUPS.values()], axis=1)

    def watch(self, main):
        """Opens an alert when a score passes the limit, and closes it when the score is back."""
        far = None
        for i, m in zip(*np.nonzero(main > 1)):
            alert = next((a for a in reversed(self.alerts) if a["unit"] == UNITS[i] and a["model"] == m
                          and (a["end"] is None or self.now - a["end"] <= JOIN_S)), None)
            if alert is None:
                alert = {"id": f"{UNITS[i]}-{list(NAMES)[m]}-{round(self.now)}", "unit": UNITS[i], "model": int(m),
                         "start": round(self.now), "high": 0, "group": None}
                self.alerts.append(alert)
            alert["end"] = None
            if main[i, m] > alert["high"]:
                far = self.distance() if far is None else far
                alert["high"], alert["group"] = round(float(main[i, m]), 3), list(GROUPS)[int(far[i].argmax())]
        for a in self.alerts:
            if a["end"] is None and main[UNITS.index(a["unit"]), a["model"]] <= 1:
                a["end"] = round(self.now)
        del self.alerts[:-200]

    # ---- the controls
    def disturb(self, unit, group, on):
        if unit not in UNITS or group not in GROUPS or not isinstance(on, bool):
            raise Refused("Unknown unit or sensor group.")
        with self.changed:
            self.on[UNITS.index(unit), list(GROUPS).index(group)] = on

    def reset(self):
        """Every unit is normal again at once, and the demo's alerts are gone."""
        with self.changed:
            self.on[:] = False
            self.strength = np.zeros_like(self.strength)
            self.recent.extend([self.strength] * WINDOW_S)
            self.alerts.clear()
            self.windows.clear(), self.raw.clear(), self.trace.clear()
            self.now -= TRACE_S + 6 * WINDOW_S
            self.advance(TRACE_S + 6 * WINDOW_S)
            self.reset_at = self.now

    reset_at = 0

    # ---- what the pages receive
    def tick(self):
        """One message for all units: small enough to send every second."""
        main, raw = self.trace[-1]
        figures, far = np.mean(self.windows, axis=0)[:, FIGURE_COLS], self.distance()
        return {"time": round(self.now), "alerts": self.alerts, "units": {
            u: {"s": rounded(main[i]), "w": rounded(raw[i]), "d": rounded(far[i], 2), "r": rounded(self.readings[-1][i]),
                "f": rounded(figures[i], 5), "on": self.since[i].astype(int).tolist()} for i, u in enumerate(UNITS)}}

    def hello(self):
        """The first message to a page: the last tick and everything before it."""
        main, raw = (np.stack(v) for v in zip(*self.trace))
        readings = np.stack(self.readings)
        return {**self.tick(), "models": list(NAMES.values()), "usual": rounded(self.usual, 5),
                "before": {u: {**self.past[u], "main": rounded(main[:, i]), "raw": rounded(raw[:, i]), "r": rounded(readings[:, i])}
                           for i, u in enumerate(UNITS)}}


class DemoHandler(Handler):
    """The logger server's page and safety checks, with the demo's own requests."""

    def do_GET(self):
        path = urlsplit(self.path).path
        if not self.own_page():
            self.json(403, {"error": "Not allowed."})
        elif path == "/api/demo/events":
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
        demo = self.server.recorder
        command = {"/api/demo/disturb": lambda: demo.disturb(data.get("unit"), data.get("group"), data.get("on")),
                   "/api/demo/reset": demo.reset}.get(urlsplit(self.path).path)
        if not command:
            return self.json(404, {"error": "Unknown request."})
        self.run_command(command)

    def events(self):
        demo, sent, reset = self.server.recorder, None, None
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            while True:
                with demo.changed:
                    demo.changed.wait_for(lambda: demo.step != sent)
                    first = sent is None or reset != demo.reset_at
                    kind, message = ("hello", demo.hello()) if first else ("tick", demo.tick())
                    sent, reset = demo.step, demo.reset_at
                self.wfile.write(f"event: {kind}\ndata: {json.dumps(message, separators=(',', ':'))}\n\n".encode())
                self.wfile.flush()
        except OSError:
            pass  # the page was closed or reloaded


class DemoServer(Server):
    def __init__(self, demo, port=PORT, dist=DIST, dev=False):
        super().__init__(demo, port, dist, dev)
        self.RequestHandlerClass = DemoHandler


def keep_going(demo, stop):
    """One second of the demo per second, without falling behind when a second took longer."""
    due = time.monotonic()
    while not stop.wait(max(0, due - time.monotonic())):
        demo.advance()
        due = max(due + 1, time.monotonic() - 5)


def running(port):
    """Whether this demo already answers on the port."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/demo/", timeout=2) as reply:
            return b"<title>Demo controls</title>" in reply.read()
    except OSError:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--web-port", type=int, default=PORT)
    ap.add_argument("--source", type=Path, default=SOURCE, help="folder with healthy_windows.csv and H2/ (models)")
    ap.add_argument("--seed", type=int, default=1, help="another number gives other units and noise; 1 is the tested one")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--dev", action="store_true", help="also accept Vite's address")
    args = ap.parse_args()
    if not args.dev and not (DIST / "demo" / "index.html").exists():
        raise SystemExit(f"The pages are not built yet. Run: {BUILD}")
    url = f"http://127.0.0.1:{DEV_PORT if args.dev else args.web_port}"
    links = f"Controls:  {url}/demo/\nDashboard: {url}/dashboard/?demo"
    if running(args.web_port):
        print(f"The demo is already running, in another window.\n{links}")
        if not args.no_browser:
            webbrowser.open(f"{url}/demo/")
        return
    print("Loading the four models...", flush=True)
    demo, stop = Demo(args.source, args.seed), threading.Event()
    try:
        server = DemoServer(demo, args.web_port, dev=args.dev)
    except OSError:
        raise SystemExit(f"Port {args.web_port} is used by another program. Close it, or add --web-port 8770.")
    threading.Thread(target=keep_going, args=(demo, stop), daemon=True).start()
    print(f"Simulated data, not measured.\n{links}\nKeep this window open. Ctrl+C = quit.", flush=True)
    if not args.no_browser:
        webbrowser.open(f"{url}/demo/")
    with server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
        finally:
            stop.set()


if __name__ == "__main__":
    main()
