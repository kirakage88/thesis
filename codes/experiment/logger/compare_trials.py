"""Check trials recorded from the page against the terminal logger's (phase 8). It only reads trials.
Plan: documents/plans/2026-12-25_logger_build_phases.md

    python compare_trials.py
    python compare_trials.py --page <data folder> --terminal <data folder> --saved <data folder>

--page      trials recorded from the page (logger_server.py --out ...)
--terminal  trials recorded with the terminal logger (trial_logger.py --out ...)
--saved     trials recorded before the page existed
"""
import argparse
import contextlib
import csv
import io
import json
import sys
import tempfile
from pathlib import Path

import trial_logger as tl

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CHECK = REPO / "calibration" / "espnow" / "logger_check"

PAGE_TRIALS, TERMINAL_TRIALS = 10, 3  # how many the plan asks for
ROWS = {**{name: rate * tl.TRIAL_S for name, rate, _, _ in tl.NODES.values()}, "line": tl.STEPS}
PROBE_ROWS = range(tl.TRIAL_S - 1, tl.TRIAL_S + 2)  # the ambient node reads its probes on its own 1-s clock
SPAN_MS = 500  # how far a sensor's first-to-last time may be from the planned 60 s
MAY_BE_NONE = {"clock_offset_ms", "start_spread_ms"}  # no internet time, or fewer than two START replies
FROM_REFETCH = {"restored_at"}  # only in trials that were completed by late current data


def trials_in(data):
    """(valid trial folders, INVALID trial folders) of every unit in a data folder."""
    units = [d for d in sorted(Path(data).glob("*/")) if d.name != tl.INVALID]
    return ([t for u in units for t in sorted(u.glob("trial_*/"))],
            [t for u in units for t in sorted((u / tl.INVALID).glob("trial_*/"))])


def is_whole(cell):
    try:
        int(cell)
        return True
    except ValueError:
        return False


def read(folder):
    """One trial: its metadata and {csv name: (columns, rows)}. Copies kept by a refetch are left out."""
    meta = json.loads((folder / "metadata.json").read_text())
    tables = {}
    for path in sorted(folder.glob("*.csv")):
        if not path.name.startswith("current_before_refetch_"):
            with open(path, newline="") as f:
                columns, *rows = list(csv.reader(f)) or [[]]
            tables[path.stem] = (columns, rows)
    return meta, tables


def fields(meta):
    """{metadata field: type name}. pair_id is only written for pre and post trials, so it is checked on its own."""
    return {k: type(v).__name__ for k, v in meta.items() if k not in FROM_REFETCH | {"pair_id"}}


def look(folders):
    """The format shared by the reference trials: file names, columns, columns with decimals, metadata types."""
    form = {"files": set(), "columns": {}, "decimals": set(), "fields": {}}
    for folder in folders:
        meta, tables = read(folder)
        form["files"] |= set(tables)
        for name, (columns, rows) in tables.items():
            form["columns"].setdefault(name, columns)
            form["decimals"] |= {(name, c) for i, c in enumerate(columns) if any(r[i] and not is_whole(r[i]) for r in rows)}
        for key, kind in fields(meta).items():
            form["fields"].setdefault(key, set()).add(kind)
    return form


def own_problems(meta, tables):
    """What is wrong with one trial by itself: completeness, sample counts and timing."""
    out = []
    want = {"complete": True, "invalid": False, "aborted": False, "receiver_lost": None, "fake_data": False,
            "nodes": list(tl.NODES), "missing_nodes": []}
    out += [f"{key} is {meta.get(key)!r}, expected {value!r}" for key, value in want.items()
            if key not in meta or meta[key] != value]
    if str(meta.get("phase")).lower() in ("pre", "post") and not str(meta.get("pair_id") or "").isdigit():
        out.append("a pre or post trial without a pair_id")
    for name, count in ROWS.items():
        if name not in tables:
            continue  # reported with the file names
        columns, rows = tables[name]
        if [r[0] for r in rows] != [str(i) for i in range(count)]:
            out.append(f"{name}.csv does not hold {columns[0]}s 0 to {count - 1} exactly once ({len(rows)} rows)")
        elif name != "line":
            span, planned = int(rows[-1][1]) - int(rows[0][1]), (count - 1) * tl.TRIAL_S * 1000 / count
            if abs(span - planned) > SPAN_MS:
                out.append(f"{name}.csv covers {span / 1000:.1f} s, expected {planned / 1000:.1f} s")
    if "probes" in tables and len(tables["probes"][1]) not in PROBE_ROWS:
        out.append(f"probes.csv has {len(tables['probes'][1])} rows, expected about {tl.TRIAL_S}")
    return out


def format_problems(meta, tables, form):
    """How one trial's files differ from the reference format."""
    out = []
    if set(tables) != form["files"]:
        out.append(f"files differ: missing {sorted(form['files'] - set(tables))}, extra {sorted(set(tables) - form['files'])}")
    for name, (columns, rows) in tables.items():
        if columns != form["columns"].get(name, columns):
            out.append(f"{name}.csv has other columns: {','.join(columns)}")
            continue
        for i, c in enumerate(columns):
            if (name, c) not in form["decimals"] and any(r[i] and not is_whole(r[i]) for r in rows):
                out.append(f"{name}.csv {c} is not a whole number, unlike the reference")
    mine = fields(meta)
    if set(mine) != set(form["fields"]):
        out.append(f"metadata fields differ: missing {sorted(set(form['fields']) - set(mine))}, "
                   f"extra {sorted(set(mine) - set(form['fields']))}")
    for key, kind in mine.items():
        known = form["fields"].get(key, {kind})
        if kind not in known and not (key in MAY_BE_NONE and "NoneType" in known | {kind}):
            out.append(f"metadata {key} is saved as {kind}, the reference has {' or '.join(sorted(known))}")
    return out


def check(folders, form):
    """{trial name: [problems]} for every trial."""
    found = {}
    for folder in folders:
        try:
            meta, tables = read(folder)
            found[folder.name] = own_problems(meta, tables) + (format_problems(meta, tables, form) if form else [])
        except (OSError, ValueError, IndexError) as e:
            found[folder.name] = [f"cannot be read ({e})"]
    return found


def features(data):
    """Run the feature script on the trials; its outputs go to a temporary folder. Returns (windows, [skipped])."""
    sys.path.insert(0, str(HERE.parent / "features"))
    import extract_features as ef
    with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()):
        rows, skipped, _ = ef.extract(data, out, ef.load_config(HERE.parent / "features" / "calibration.json"))
    return sum(map(len, rows.values())), [f"{s['trial']}: {s['reason']}" for s in skipped]


def acted_out(folders):
    """Which of the plan's step 3 trials are in INVALID."""
    seen = {"cable pulled during a trial": 0, "stopped": 0, "undone": 0}
    for folder in folders:
        meta = json.loads((folder / "metadata.json").read_text())
        seen["cable pulled during a trial"] += bool(meta.get("receiver_lost"))
        seen["stopped"] += bool(meta.get("aborted"))
        seen["undone"] += meta.get("invalid_by") == "undo"
    return seen


def compare(page, terminal, saved):
    """Print the whole check. Returns "PASS", "FAIL" or "NOT FINISHED"."""
    failed, waiting = False, []
    (new, new_invalid), (term, _), (old, _) = trials_in(page), trials_in(terminal), trials_in(saved)

    def report(title, folders, form):
        nonlocal failed
        found = check(folders, form)
        bad = {name: problems for name, problems in found.items() if problems}
        failed |= bool(bad)
        print(f"  {title}: {len(found) - len(bad)} of {len(found)} fine")
        for name, problems in bad.items():
            for p in problems:
                print(f"    PROBLEM {name}: {p}")

    print(f"Page trials:     {len(new)} valid, {len(new_invalid)} in {tl.INVALID}  ({page})")
    print(f"Terminal trials: {len(term)} valid  ({terminal})")
    print(f"Earlier trials:  {len(old)} valid  ({saved})\n")

    if len(new) < PAGE_TRIALS:
        waiting.append(f"{PAGE_TRIALS - len(new)} more complete trials from the page")
    if len(term) < TERMINAL_TRIALS:
        waiting.append(f"{TERMINAL_TRIALS - len(term)} more complete trials with the terminal logger")
    if term:
        report("Terminal trials against the earlier ones" if old else "Terminal trials", term, look(old) if old else None)
    if new:
        report("Page trials against the terminal's" if term else "Page trials against the earlier ones" if old else "Page trials",
               new, look(term or old) if term or old else None)
        windows, skipped = features(page)
        want = 6 * len(new)
        failed |= windows != want or bool(skipped)
        print(f"  Feature script: {windows} of {want} windows")
        for s in skipped:
            print(f"    PROBLEM {s}")

    seen = acted_out(new_invalid)
    print("  Found in the page's INVALID folder: " + ", ".join(f"{what} {n}" for what, n in seen.items()))
    waiting += [f"a page trial: {what}" for what, n in seen.items() if not n]

    result = "FAIL" if failed else "NOT FINISHED" if waiting else "PASS"
    print(f"\n{result}")
    for w in waiting:
        print(f"  still to do: {w}")
    if result == "PASS":
        print("  The files are right. Check by eye that the page itself behaved (reload, both cable pulls, Live, Edit trials).")
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--page", type=Path, default=CHECK / "page")
    ap.add_argument("--terminal", type=Path, default=CHECK / "terminal")
    ap.add_argument("--saved", type=Path, default=REPO / "experiment" / "data")
    args = ap.parse_args()
    raise SystemExit(compare(args.page, args.terminal, args.saved) != "PASS")


if __name__ == "__main__":
    main()
