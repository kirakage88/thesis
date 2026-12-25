"""Live vibration check, not a trial. Plan: documents/plans/2026-12-25_vibration_live_check.md

    python vibration_live.py                        start once, then type a label for each run
    python vibration_live.py --label strip          one run only
    python vibration_live.py --summary              table of saved runs, no hardware

Close the trial logger and Serial Monitor first (one program per COM port).
Ctrl+C or closing the plot window stops the run early; what was received is still saved.
"""
import argparse
import csv
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "features"))
from extract_features import Skip, load_config, vibration_features  # noqa: E402
from trial_logger import parse_data_line  # noqa: E402

NODE = 3
RATE = 100
WINDOW = 10 * RATE  # same 10-s window as the thesis features
OUT = HERE.parents[2] / "calibration" / "vibration_checks"


def to_ms2(counts, cfg):
    """Raw counts (n, 3) -> offset-corrected m/s^2."""
    v = cfg["vibration"]
    offsets = [v["offsets_ms2"][k] for k in ("ax", "ay", "az")]
    return counts / v["counts_per_g"] * v["g"] - offsets


def windows(xyz):
    """Complete 10-s windows only; a window with a lost packet is left out."""
    for i in range(0, len(xyz) - WINDOW + 1, WINDOW):
        w = xyz[i:i + WINDOW]
        if not np.isnan(w).any():
            yield w


def spectrum(xyz):
    """(frequency, amplitude) of the three axes combined, 0 Hz removed."""
    power = (np.abs(np.fft.rfft(xyz - xyz.mean(axis=0), axis=0)) ** 2).sum(axis=1)
    return np.fft.rfftfreq(len(xyz), 1 / RATE)[1:], 2 * np.sqrt(power[1:]) / len(xyz)


def run_stats(xyz):
    """(windows used, mean per axis, [(rms, kurtosis, peak Hz) per window])."""
    rows = []
    for w in windows(xyz):
        try:
            rows.append(vibration_features(w, RATE))
        except Skip as e:
            print("  window left out:", e)
    return len(rows), np.nanmean(xyz, axis=0), np.array(rows)


def save(path, samples):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample", "t_ms", "ax", "ay", "az"])
        for k in sorted(samples):
            w.writerow([k, k * 1000 // RATE, *samples[k]])


def load(path):
    """Saved run -> (n, 3) counts, NaN where samples were lost."""
    data = np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2)
    out = np.full((int(data[:, 0].max()) + 1, 3), np.nan)
    out[data[:, 0].astype(int)] = data[:, 2:5]
    return out


def label_of(path):
    return path.stem.rsplit("_", 2)[0]  # <label>_<date>_<time>


def reference_spectrum(cfg, folder):
    """Average spectrum of every saved 'normal' window, or None."""
    spectra = [spectrum(w) for p in sorted(folder.glob("normal_*.csv")) for w in windows(to_ms2(load(p), cfg))]
    if not spectra:
        return None
    return spectra[0][0], np.mean([a for _, a in spectra], axis=0)


def summary(cfg, folder):
    paths = sorted(folder.glob("*.csv"), key=lambda p: p.stem[-15:])
    if not paths:
        print(f"No saved runs in {folder}")
        return
    print(f"\n{'run':34s} {'win':>3s} {'RMS (m/s^2)':>17s} {'excess kurtosis':>17s} {'peak Hz':>9s}")
    by_label = {}
    for p in paths:
        n, _, rows = run_stats(to_ms2(load(p), cfg))
        if not n:
            print(f"{p.stem:34s} {0:3d}  no complete 10-s window")
            continue
        m, sd = rows.mean(axis=0), rows.std(axis=0)
        print(f"{p.stem:34s} {n:3d} {m[0]:9.4f} ± {sd[0]:.4f} {m[1]:9.2f} ± {sd[1]:.2f} {np.median(rows[:, 2]):9.1f}")
        by_label.setdefault(label_of(p), []).append(m)
    print("\nBy label (mean of run means; range = lowest to highest run)")
    for label, means in by_label.items():
        a = np.array(means)
        print(f"  {label:14s} {len(a)} run(s)  RMS {a[:, 0].mean():.4f} [{a[:, 0].min():.4f}, {a[:, 0].max():.4f}]"
              f"  kurtosis {a[:, 1].mean():.2f} [{a[:, 1].min():.2f}, {a[:, 1].max():.2f}]")


def read_receiver(port, trial_id, samples, stop):
    """Background thread: put this run's vibration samples into {sample index: (ax, ay, az)}."""
    while not stop.is_set():
        try:
            line = port.readline().decode("ascii", "replace").strip()
        except OSError as e:
            print("  receiver connection lost:", e)
            return
        if line.startswith("ERR"):
            print("  receiver:", line)
        d = parse_data_line(line)
        if d and d["node"] == NODE and d["trial"] == trial_id:
            per = len(d["samples"])
            for i, v in enumerate(d["samples"]):
                samples[d["seq"] * per + i] = v


def as_array(samples):
    got = dict(samples)  # copy: the reader thread keeps adding
    if not got:
        return np.empty((0, 3))
    out = np.full((max(got) + 1, 3), np.nan)
    for k, v in got.items():
        out[k] = v
    return out


def record(port, args, cfg):
    reference = reference_spectrum(cfg, args.out)
    plt.ion()
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(11, 7), layout="constrained")
    lines = [top.plot([], [], lw=0.8, label=n)[0] for n in "XYZ"]
    top.set(xlabel="time (s)", ylabel="m/s^2, each axis mean removed")
    top.legend(loc="upper right")
    if reference:
        bottom.plot(*reference, color="0.65", lw=1, label="saved normal runs")
    spec = bottom.plot([], [], lw=1, label=args.label)[0]
    bottom.set(xlabel="frequency (Hz)", ylabel="amplitude (m/s^2)", xlim=(0, 50))
    bottom.legend(loc="upper right")

    samples, stop = {}, threading.Event()
    trial_id = int(time.time()) % 60000 + 1
    port.reset_input_buffer()
    port.write(f"s {trial_id}\n".encode())
    reader = threading.Thread(target=read_receiver, args=(port, trial_id, samples, stop), daemon=True)
    reader.start()
    print(f"Recording '{args.label}' for {args.seconds} s...")
    start, warned = time.monotonic(), False
    try:
        # 2 s extra so that late or resent packets still arrive
        while time.monotonic() - start < args.seconds + 2 and plt.fignum_exists(fig.number):
            xyz = to_ms2(as_array(samples), cfg)
            if len(xyz) > 1:
                first = max(0, len(xyz) - 5 * RATE)
                recent = xyz[first:] - np.nanmean(xyz[first:], axis=0)
                t = np.arange(first, len(xyz)) / RATE
                for i, line in enumerate(lines):
                    line.set_data(t, recent[:, i])
                last = xyz[-WINDOW:]
                last = last[~np.isnan(last).any(axis=1)]
                if len(last) >= 2 * RATE:
                    spec.set_data(*spectrum(last))
                for ax in (top, bottom):
                    ax.relim()
                    ax.autoscale_view(scalex=ax is top)
                top.set_title(f"{args.label}: {time.monotonic() - start:.0f} s")
            elif not warned and time.monotonic() - start > 4:
                warned = True
                print("  No vibration data yet. Is the node on, and is the COM port the receiver's?")
            plt.pause(0.2)
    except KeyboardInterrupt:
        print("  Stopped early.")
    finally:
        stop.set()
        reader.join(timeout=2)
        port.write(b"a\n")  # ends the node's 60-s recording

    keep = {k: v for k, v in samples.items() if k < args.seconds * RATE}
    if not keep:
        print("Nothing received; no file saved.")
        plt.close(fig)
        return None
    path = args.out / f"{args.label}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    save(path, keep)

    xyz = to_ms2(load(path), cfg)
    n, mean, rows = run_stats(xyz)
    print(f"\nSaved {path}")
    print(f"  samples {len(keep)}/{args.seconds * RATE}, complete 10-s windows: {n}")
    print(f"  mean  X {mean[0]:+.4f}  Y {mean[1]:+.4f}  Z {mean[2]:+.4f} m/s^2")
    if n:
        print(f"  RMS {rows[:, 0].mean():.4f} m/s^2   excess kurtosis {rows[:, 1].mean():.2f}   "
              f"peak {np.median(rows[:, 2]):.1f} Hz")
    summary(cfg, args.out)
    if plt.fignum_exists(fig.number):
        print("\nClose the plot window to continue.")
        plt.ioff()
        plt.show()
    plt.close(fig)
    return path


def valid_label(label):
    return label.replace("-", "").replace("_", "").isalnum()


def menu(port, args, cfg):
    """Ask for a label, record, repeat. Enter repeats the last label."""
    last = "normal"
    while True:
        try:
            typed = input(f"\nLabel for the next run (Enter = {last}, s = table of runs, q = quit): ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if typed.lower() == "q":
            break
        if typed.lower() == "s":
            summary(cfg, args.out)
        elif typed and not valid_label(typed):
            print("  Use letters, digits, - or _ only.")
        else:
            last = args.label = typed or last
            record(port, args, cfg)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="COM11", help="receiver's COM port")
    ap.add_argument("--label", help="record one run with this label and exit")
    ap.add_argument("--seconds", type=int, default=60, help="10 to 60")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--summary", action="store_true", help="only print the table of saved runs")
    args = ap.parse_args()
    cfg = load_config(HERE.parent / "features" / "calibration.json")
    if args.summary:
        return summary(cfg, args.out)
    if args.label is not None and not valid_label(args.label):
        ap.error("--label may only use letters, digits, - or _")
    if not 10 <= args.seconds <= 60:
        ap.error("--seconds must be 10 to 60")
    import serial  # pyserial

    with serial.Serial(args.port, 115200, timeout=0.2) as port:
        time.sleep(2)  # the board may restart when the port opens
        if args.label:
            record(port, args, cfg)
        else:
            menu(port, args, cfg)


if __name__ == "__main__":
    main()
