"""Sends SIMULATED data of one unit to the dashboard on the internet, live, to try it without the nodes.
Plan: documents/plans/2026-12-25_real_live_dashboard.md

    python codes/experiment/live/simulate_live.py
    python codes/experiment/live/simulate_live.py --unit E103-1 --minutes 20

NOT REAL DATA. The page shows "Simulated data" as long as any of it is in the database. Delete it afterwards:
dashboard, Setup, Reset data. live_dashboard.py does not start before that, so the two never mix.
While it runs, type a number and Enter: 1 ambient, 2 thermal, 3 current, 4 vibration, 5 airflow (again = back to normal),
0 = everything normal, q = stop. The numbers come from the same generator as the demo of the defense.
"""
import argparse
import math
import queue
import sys
import threading
import time
import urllib.error
import uuid

import live_dashboard as ld
from demo_server import GROUPS, SOURCE, UNITS, Demo
from live_dashboard import FEATURES, READINGS, iso, number

SIMULATED = {"simulated": True}


def pretend_spectrum(rms, peak):
    """MADE UP, like everything here: a floor and one peak with this strength at this frequency, 0.1 to 50 Hz."""
    top = rms * 2 ** 0.5
    return [round(float(top * (0.03 + 0.02 * abs(math.sin(1.7 * k)) + 0.95 * math.exp(-((k / 10 - peak) / 0.25) ** 2))), 5)
            for k in range(1, 501)]


class Simulation:
    """One unit of the demo, second by second, as rows for the database."""

    def __init__(self, unit, put, source=SOURCE, seed=None, now=None):
        self.demo = Demo(source, seed, now)
        self.unit, self.put, self.place = unit, put, UNITS.index(unit) if unit in UNITS else 0
        self.scores, self.second = ld.Scores(self.demo.score, unit), 0

    def advance(self, ms):
        """The second that starts at `ms`."""
        self.demo.advance()
        values = self.demo.readings[-1][self.place]
        self.put("readings", [{"unit_id": self.unit, "measured_at": iso(ms), **SIMULATED, **{k: number(v) for k, v in zip(READINGS, values)}}])
        self.second += 1
        if self.second % 10:
            return
        start, features = ms - 9000, dict(zip(FEATURES, self.demo.windows[-1][self.place]))
        window = str(uuid.uuid5(uuid.NAMESPACE_URL, f"simulated/{self.unit}/{start}"))
        self.put("windows", [{"id": window, "unit_id": self.unit, "started_at": iso(start), **SIMULATED, **{k: number(v) for k, v in features.items()}}])
        self.put("spectra", [{"unit_id": self.unit, "measured_at": iso(start), **SIMULATED,
                              "amp": pretend_spectrum(features["vib_rms"], features["vib_peak_freq"])}])
        scores, alerts = self.scores.add(start, window, features)
        self.put("scores", scores)
        self.send_alerts(alerts)

    def send_alerts(self, alerts):
        if alerts:
            self.put("alerts", [{**a, **SIMULATED} for a in alerts])

    def command(self, text):
        """Does what was typed and returns what to say."""
        on, names = self.demo.on[self.place], list(GROUPS)
        if text == "0":
            on[:] = False
        elif text in ("1", "2", "3", "4", "5"):
            self.demo.disturb(UNITS[self.place], names[int(text) - 1], not on[int(text) - 1])
        else:
            return "Type 1 to 5, 0 or q."
        off = [n for n, x in zip(names, on) if x]
        return f"Destabilized: {', '.join(off)}. The score follows within about a minute." if off else "Everything is going back to normal."


def keep_models(base, tables):
    """A reset while this runs also deletes the simulated models. Without them the database refuses the scores."""
    try:
        if not base.request("GET", "models?select=id&limit=1"):
            base.save_models(*tables)
            print("The data was reset. Sending again.", flush=True)
    except OSError:
        pass  # no internet: the next window tries again


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--unit", default="S104-1")
    ap.add_argument("--minutes", type=int, default=10, choices=range(0, 61), metavar="0-60", help="minutes of data before now, so that the charts are not empty")
    args = ap.parse_args()

    base = ld.Supabase.from_file()
    # With models of real healthy data the simulation follows those; until then the synthetic ones, marked as simulated.
    real = ld.Scores.load()
    source = ld.REAL if real else SOURCE
    try:
        base.check_unit(args.unit)
        if base.request("GET", f"readings?select=unit_id&unit_id=eq.{args.unit}&simulated=eq.false&limit=1"):
            raise SystemExit(f"{args.unit} has real measurements. Choose another unit with --unit.")
        print("Preparing the simulated unit...", flush=True)
        rows = []
        sim = Simulation(args.unit, lambda table, some: rows.append((table, some)), source)
        tables = ld.Scores.tables(sim.demo.score, source, simulated=not real)
        base.save_models(*tables)
        base.request("PATCH", f"alerts?unit_id=eq.{args.unit}&ended_at=is.null", {"ended_at": iso(time.time() * 1000)})
    except urllib.error.HTTPError as e:
        raise SystemExit(ld.refused(e))
    except OSError as e:
        raise SystemExit(f"Supabase cannot be reached: {e}")

    offset = ld.tl.ntp_offset_ms() or 0
    ms = (int(time.time() + offset / 1000) - args.minutes * 60) * 1000
    for _ in range(args.minutes * 60):
        sim.advance(ms)
        ms += 1000
    for table in ("readings", "windows", "spectra", "scores", "alerts"):  # together, so that they go out in a few requests
        base.put(table, [r for t, some in rows if t == table for r in some])
    sim.put = base.put
    base.start()

    typed = queue.Queue()
    threading.Thread(target=lambda: [typed.put(line.strip().lower()) for line in sys.stdin], daemon=True).start()
    print(f"SIMULATED data of {args.unit} is on its way to the dashboard.\n"
          "1 ambient, 2 thermal, 3 current, 4 vibration, 5 airflow, 0 = normal, q = stop", flush=True)
    try:
        while True:
            now = time.time() * 1000 + offset
            if now - ms > 60_000:  # the laptop slept
                ms = int(now // 1000) * 1000
            while ms + 1000 <= now:
                if sim.second % 10 == 9:
                    keep_models(base, tables)
                sim.advance(ms)
                ms += 1000
            try:
                text = typed.get(timeout=0.2)
            except queue.Empty:
                continue
            if text == "q":
                break
            if text:
                print(sim.command(text), flush=True)
    except KeyboardInterrupt:
        pass
    sim.send_alerts(sim.scores.quiet(ms, 0))
    base.stop()
    print("Stopped." + (f" {len(base.rows)} rows could not be sent." if base.rows else "") + " To delete the simulated data: dashboard, Setup, Reset data.")


if __name__ == "__main__":
    main()
