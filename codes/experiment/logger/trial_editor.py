"""Edit the metadata of one session's trials at once (unit -> visit -> session).

    python codes/experiment/logger/trial_editor.py            (uses experiment/data)
    python codes/experiment/logger/trial_editor.py --data DIR

Pick a unit, a visit and a session, then answer each field. Enter keeps the current value, '-' clears it.
'a' instead of a session edits the whole visit, except phase and fault type.
'i 2' makes every trial of session 2 invalid (moved to INVALID with your reason; nothing is deleted).
Nothing is written until you confirm. The chosen trials in INVALID get the same values.
Afterwards pair_id is renumbered for the unit (the logger's own rule)."""

import argparse
import json
import tempfile
from pathlib import Path

from trial_logger import INVALID, move_invalid, renumber_pairs, scan_unit

DATA = Path(__file__).resolve().parents[3] / "experiment" / "data"

# field -> (label, {option: explanation} or None for free text)
FIELDS = {
    "phase": ("phase", {
        "normal": "healthy unit",
        "pre": "injected unit, before the fault",
        "post": "injected unit, with the fault",
        "recovery": "injected unit, after removing the fault"}),
    "fault_type": ("fault type", {
        "none": "healthy unit",
        "blocked_return_air": "F1",
        "reduced_fan_speed": "F2",
        "loose_front_panel": "F3"}),
    "location": ("location", None),
    "setpoint_meta": ("set point (deg C)", None),
    "room_air_speed": ("room air speed (m/s)", None),
    "room_air_speed_method": ("room air speed method", {
        "thermal": "low-speed thermal anemometer",
        "vane": "lab rotating vane (only if it passed the room check)",
        "constant": "assumed constant 0.1 m/s"}),
}
NUMERIC = ("setpoint_meta", "room_air_speed")
PER_SESSION = ("phase", "fault_type")  # not offered when editing a whole visit


def list_units(base):
    """[(unit folder, {visit_id: trials})], trials being scan_unit entries."""
    units = []
    for unit_dir in sorted(d for d in base.iterdir() if d.is_dir() and d.name != INVALID):
        groups = {}
        for e in scan_unit(unit_dir):
            groups.setdefault(str(e.get("visit_id") or "?"), []).append(e)
        if groups:
            units.append((unit_dir, groups))
    return units


def current(trials, key):
    """The value shared by the visit's trials, or a note that they differ."""
    values = sorted({str(t.get(key) or "") for t in trials})
    if len(values) == 1:
        return values[0] or "blank"
    return "mixed: " + ", ".join(v or "blank" for v in values)


def day(name):
    d = name[6:14]
    return f"{d[:4]}-{d[4:6]}-{d[6:]}" if d.isdigit() else "?"


def count(trials):
    valid = sum(not t["invalid"] for t in trials)
    return f"{valid} valid, {len(trials) - valid} invalid"


def show_units(units):
    print("\nUnits:")
    for n, (unit_dir, groups) in enumerate(units, 1):
        trials = [t for g in groups.values() for t in g]
        print(f"  {n:>3}. {unit_dir.name}: {len(groups)} visit(s), {count(trials)}")


def show_visits(unit_dir, groups):
    print(f"\n{unit_dir.name} visits:")
    for visit in sorted(groups, key=lambda v: (not v.isdigit(), int(v) if v.isdigit() else 0, v)):
        trials = groups[visit]
        days = ", ".join(sorted({day(t["name"]) for t in trials}))
        print(f"  visit {visit}  ({days}): {count(trials)}")
        print("       " + " | ".join(f"{label}: {current(trials, key)}" for key, (label, _) in FIELDS.items()))


def ask(key, label, options, trials):
    """The new value, '' to clear, or None to keep."""
    print(f"\n{label} [now: {current(trials, key)}]")
    names = list(options or {})
    for i, name in enumerate(names, 1):
        print(f"    {i} = {name:<20} {options[name]}")
    while True:
        ans = input("  new value (Enter = keep, - = clear): ").strip()
        if not ans:
            return None
        if ans == "-":
            return ""
        if options:
            if ans.isdigit() and 1 <= int(ans) <= len(names):
                return names[int(ans) - 1]
            if ans.lower() in names:
                return ans.lower()
            print(f"  Choose 1 to {len(names)} or type the name.")
            continue
        if key in NUMERIC:
            try:
                float(ans)
            except ValueError:
                print("  Type a number.")
                continue
        return ans


def apply(unit_dir, trials, changes):
    for t in trials:
        mf = Path(t["folder"]) / "metadata.json"
        meta = json.loads(mf.read_text())
        meta.update(changes)
        mf.write_text(json.dumps(meta, indent=2))
    renumber_pairs(unit_dir)


def span(numbers):
    values = sorted(int(n) for n in numbers if str(n).isdigit())
    return f"{values[0]} to {values[-1]}" if values else "none"


def preview_pairs(unit_dir, trials, changes):
    """{trial name: pair_id} as it would be after saving: the changes are applied to a temporary copy."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)
        edited = {t["name"] for t in trials}
        for t in scan_unit(unit_dir):
            source = Path(t["folder"])
            target = copy / source.relative_to(unit_dir)
            target.mkdir(parents=True)
            meta = json.loads((source / "metadata.json").read_text())
            if t["name"] in edited:
                meta.update(changes)
            (target / "metadata.json").write_text(json.dumps(meta))
        return renumber_pairs(copy)


def pair_changes(unit_dir, trials, changes):
    """(number of trials whose pair_id would change, [(visit, session_id, span now, span after)])."""
    pairs = preview_pairs(unit_dir, trials, changes)
    everyone = scan_unit(unit_dir)
    moved = [t for t in everyone if str(t.get("pair_id") or "") != pairs[t["name"]]]

    def where(t):
        return str(t.get("visit_id") or "?"), str(t.get("session_id") or "")

    groups = []
    for v, session in sorted({where(t) for t in moved}):
        group = [t for t in everyone if where(t) == (v, session)]
        groups.append((v, session, span(t.get("pair_id") for t in group), span(pairs[t["name"]] for t in group)))
    return len(moved), groups


def sessions_of(trials):
    """[(session_id, trials)], oldest first; '' collects the trials saved without one."""
    groups = {}
    for t in trials:  # scan_unit order: oldest first
        groups.setdefault(str(t.get("session_id") or ""), []).append(t)
    return list(groups.items())


def show_sessions(unit_dir, visit, sessions):
    print(f"\n{unit_dir.name}, visit {visit} sessions:")
    for n, (session, trials) in enumerate(sessions, 1):
        name = f"session {session}" if session else "no session ID"
        print(f"  {n:>3}. {name} | phase: {current(trials, 'phase')} | "
              f"fault: {current(trials, 'fault_type')} | {count(trials)}")
    print("    a. all sessions (not phase or fault type)")
    print("    i <number>. make that whole session invalid")


def show_preview(unit_dir, title, trials, changes):
    print(f"\nPreview: {title}, {count(trials)} (* = changes)")
    print(f"    {'field':<24} {'now':<22} after saving")
    for key, (label, _) in FIELDS.items():
        now = current(trials, key)
        after = (changes[key] or "blank") if key in changes else now
        print(f"  {'*' if key in changes else ' '} {label:<24} {now:<22} {after}")
    moved, groups = pair_changes(unit_dir, trials, changes)
    if not moved:
        print("    pair_id: no change")
        return
    print(f"  * pair_id changes in {moved} trials of this unit:")
    for v, session, before, after in groups:
        name = f"session {session}" if session else "no session ID"
        print(f"      visit {v}, {name}: {before} -> {after}")


def edit(unit_dir, title, trials, skip=()):
    print(f"\n{title}: {len(trials)} trials")
    changes = {}
    for key, (label, options) in FIELDS.items():
        if key in skip:
            continue
        value = ask(key, label, options, trials)
        if value is not None and any(str(t.get(key) or "") != value for t in trials):
            changes[key] = value
    if not changes:
        print("\nNothing to change.")
        return
    show_preview(unit_dir, title, trials, changes)
    healthy = not unit_dir.name.upper().startswith("INJ-")
    if healthy and (changes.get("phase") not in (None, "", "normal") or changes.get("fault_type") not in (None, "", "none")):
        print("  WARNING: this unit ID means healthy, so the feature script will skip these trials.")
    if input("Save? [y/N]: ").strip().lower() != "y":
        print("Not saved.")
        return
    apply(unit_dir, trials, changes)
    print("Saved, and pair_id renumbered.")


def main():
    ap = argparse.ArgumentParser(description="Edit the metadata of a session's or visit's trials.")
    ap.add_argument("--data", default=str(DATA), help="data folder that holds the unit folders")
    base = Path(ap.parse_args().data)
    while True:
        units = list_units(base)
        if not units:
            raise SystemExit(f"No trials found in {base}")
        show_units(units)
        ans = input("\nUnit number (q = quit): ").strip().lower()
        if ans in ("q", ""):
            return
        if ans.isdigit() and 1 <= int(ans) <= len(units):
            choose_visit(base, units[int(ans) - 1][0])
        else:
            print(f"Type 1 to {len(units)}, or q.")


def invalidate(unit_dir, title, trials):
    valid = [t for t in trials if not t["invalid"]]
    if not valid:
        print("\nThat session has no valid trials.")
        return
    reason = input(f"\n{title}: why are these trials invalid? (Enter = cancel): ").strip()
    if not reason or input(f"Move {len(valid)} trial(s) to {INVALID}? [y/N]: ").strip().lower() != "y":
        print("Nothing changed.")
        return
    for t in valid:
        move_invalid(t["folder"], reason, "editor")
    renumber_pairs(unit_dir)
    print(f"Moved {len(valid)} trial(s) to {INVALID}, and pair_id renumbered.")


def choose_visit(base, unit_dir):
    while True:
        groups = dict(list_units(base))[unit_dir]  # read again after each edit
        show_visits(unit_dir, groups)
        ans = input("\nVisit id (b = back to units): ").strip()
        if ans.lower() in ("b", ""):
            return
        if ans in groups:
            choose_session(base, unit_dir, ans)
        else:
            print(f"Type one of: {', '.join(groups)}, or b.")


def choose_session(base, unit_dir, visit):
    while True:
        trials = dict(list_units(base))[unit_dir].get(visit)  # read again after each edit
        if not trials:
            return
        sessions = sessions_of(trials)
        show_sessions(unit_dir, visit, sessions)
        ans = input("\nSession number, a = all, i <number> = invalidate (b = back to visits): ").strip().lower()
        if ans in ("b", ""):
            return
        title = f"{unit_dir.name} visit {visit}"
        if ans.startswith("i"):
            number = ans[1:].strip()
            if number.isdigit() and 1 <= int(number) <= len(sessions):
                session, chosen = sessions[int(number) - 1]
                invalidate(unit_dir, f"{title}, session {session or '(no ID)'}", chosen)
            else:
                print(f"Type i and a session number, 1 to {len(sessions)}.")
        elif ans == "a":
            edit(unit_dir, f"{title}, all sessions", trials, skip=PER_SESSION)
        elif ans.isdigit() and 1 <= int(ans) <= len(sessions):
            session, chosen = sessions[int(ans) - 1]
            edit(unit_dir, f"{title}, session {session or '(no ID)'}", chosen)
        else:
            print(f"Type 1 to {len(sessions)}, a, i <number>, or b.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
