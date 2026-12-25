"""Trial logger (Option A). Plan: documents/plans/2026-12-17_logger_and_t4a_setup.md

Nodes 1, 3, 4 -> ESP-NOW -> receiver -> USB -> this script.
Node 2 (current) -> Wi-Fi -> Supabase -> fetched here after each trial.

    python trial_logger.py --port COM11 --t4a
    python trial_logger.py --port COM11 --check      (connection check only)
    python trial_logger.py --refetch <trial folder>
    python trial_logger.py --port COM11 --unit-id AC-07   (skip the unit_id question)

Trials are saved in <data folder>/<unit_id>/ (with that unit's own INVALID folder). When the unit already has
trials from an earlier session, they are listed first and you choose to continue the last visit or start a new one.
"""
import re
import argparse
import csv
import json
import socket
import struct
import time
import urllib.request
from datetime import datetime, timezone
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRIAL_S = 60
STEPS = TRIAL_S * 10  # one built line per 100 ms

# node id: name, samples per second, value names, struct code of one value in the REAL payloads
# (ambient: float; vibration: int16 raw counts; current: float amps RMS; airflow: float m/s, all uncalibrated)
NODES = {
    1: ("ambient", 10, ["temperature", "rh"], "f"),
    2: ("current", 10, ["current_rms"], "f"),
    3: ("vibration", 100, ["ax", "ay", "az"], "h"),
    4: ("airflow", 10, ["airflow"], "f"),
}
FAKE_CODE = {1: "I", 2: "I", 3: "H", 4: "I"}  # the test sketches send counters instead
COUNTS_PER_G = 8192  # MPU6500 at +-4 g
SENSOR_NODES = {"ambient": [1], "current": [2], "vibration": [3], "airflow": [4],
                "espnow": [1, 3, 4]}  # espnow = the three ESP-NOW sensors together, without the Wi-Fi current node
PER_PACKET = {1: 10, 3: 25, 4: 10}  # samples per ESP-NOW packet (so expected packets = samples / this)
STATUS_FORMAT = "<IHHHHHHBB"  # NodeStatus in espnow_proto.h
STATUS_FIELDS = ("uptime_ms", "last_start_trial", "packets_made", "packets_acked", "waiting", "dropped",
                 "send_fail", "running", "reserved")
ECHO_FORMAT = STATUS_FORMAT + "6f"  # EchoReport in espnow_proto.h: NodeStatus + 6 latest readings
AMBIENT_EXTRA = 16  # real ambient packet: probe A, B, C (floats) + probe reading time (int32 ms)
NO_PROBE_TIME = -2**31  # the node had no probe reading yet
META_FIELDS = ["unit_id", "unit_type", "visit_id", "phase", "fault_type", 
               "location", "setpoint_meta", "room_air_speed", "room_air_speed_method"]


def probe_placements(path=HERE.parent / "features" / "calibration.json"):
    """Probe letter -> where it is mounted (inlet/outlet/coil), from the feature script's probe_roles.
    Used only in on-screen text; saved files keep the probe letters. Empty if the file cannot be read."""
    try:
        return {letter: role for role, letter in json.loads(path.read_text())["probe_roles"].items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


PROBE_PLACEMENT = probe_placements()


def probe_name(letter):
    """'A (outlet)', or just 'A' if the placement is not known."""
    role = PROBE_PLACEMENT.get(letter)
    return f"{letter} ({role})" if role else letter


# ---------------------------------------------------------------- receiver (USB)
def parse_data_line(line, fake=False):
    """D,node,trial,seq,arrival_us,rssi,len,t_first_ms,count,payloadhex -> dict, or None."""
    p = line.split(",")
    if len(p) != 10 or p[0] != "D":
        return None
    try:
        node, trial, seq, arrival, rssi, _, t_first, count = map(int, p[1:9])
        payload = bytes.fromhex(p[9])
        _, _, names, code = NODES[node]
        probes = None
        if fake:
            code = FAKE_CODE[node]
        elif node == 1:  # real ambient packet: floats + probes
            if len(payload) != count * 8 + AMBIENT_EXTRA:
                return None
            probes = struct.unpack_from("<fffi", payload, count * 8)
            payload = payload[:count * 8]
        size = struct.calcsize("<" + code * len(names))
        if len(payload) != count * size:
            return None
        samples = [struct.unpack_from("<" + code * len(names), payload, i * size) for i in range(count)]
    except (ValueError, KeyError):
        return None
    return {"node": node, "trial": trial, "seq": seq, "rssi": rssi, "t_first": t_first, "samples": samples, "probes": probes}


def abort_key_pressed():
    """True if the user pressed a (Windows console); other keys are thrown away."""
    try:
        import msvcrt
    except ImportError:
        return False
    pressed = False
    while msvcrt.kbhit():
        if msvcrt.getwch().lower() == "a":
            pressed = True
    return pressed


def collect(port, trial_id, seconds, clock=time.monotonic, fake=False, state=None, abort=None, on_progress=None):
    """Read the receiver for `seconds`. Returns ({(node, seq): packet}, {node: START reply arrival_us}, duplicates).
    `state` (a dict) gets "aborted" (the user pressed a or Ctrl+C) or "lost" (the receiver's USB connection failed);
    reading stops at once and what was collected so far is returned.
    `on_progress` (optional) is told ("recording", elapsed=s, packets={node: n}) about 4 times a second, "aborted" and "lost"."""
    packets, acks, dups = {}, {}, 0
    state = state if state is not None else {}
    end = clock() + seconds
    last_print = clock()
    last_told = None
    try:
        while clock() < end:
            if on_progress and (last_told is None or clock() - last_told >= 0.25):
                last_told = clock()
                on_progress("recording", elapsed=last_told - (end - seconds),
                            packets={n: sum(1 for k in packets if k[0] == n) for n in NODES})
            if abort and abort():
                state["aborted"] = True
                break
            try:
                line = port.readline().decode("ascii", "replace").strip()
            except OSError as e:
                state["lost"] = str(e) or "receiver connection lost"
                break
            if line.startswith("A,"):
                p = line.split(",")
                if len(p) == 6 and int(p[2]) == trial_id:
                    acks[int(p[1])] = int(p[3])
            elif line.startswith("ERR"):
                print("  receiver:", line)
            else:
                d = parse_data_line(line, fake)
                if d and d["trial"] == trial_id:
                    key = (d["node"], d["seq"])
                    if key in packets:
                        dups += 1
                    packets[key] = d
            if clock() - last_print >= 10:
                last_print = clock()
                got = {n: sum(1 for k in packets if k[0] == n) for n in NODES}
                print(f"  {end - clock():3.0f} s left, packets: " + ", ".join(f"node{n}={c}" for n, c in got.items() if c))
    except KeyboardInterrupt:
        state["aborted"] = True
    if on_progress and state:
        on_progress("lost" if state.get("lost") else "aborted")
    return packets, acks, dups


def samples_from_packets(packets, node):
    """{sample index: (t_ms, values, rssi)}; the index comes from the packet number."""
    rate = NODES[node][1]
    out = {}
    for (n, seq), d in packets.items():
        if n != node:
            continue
        per = len(d["samples"])
        for i, values in enumerate(d["samples"]):
            out[seq * per + i] = (d["t_first"] + i * 1000 / rate, list(values), d["rssi"])
    return {k: v for k, v in out.items() if k < TRIAL_S * rate}


def probes_from_packets(packets):
    """Probe readings sent by the ambient node: [(t_ms relative to START, A, B, C)], one per reading, oldest first."""
    seen = {}
    for (n, _), d in packets.items():
        if n == 1 and d.get("probes"):
            a, b, c, t = d["probes"]
            if t != NO_PROBE_TIME:
                seen[t] = (t, a, b, c)
    return [seen[t] for t in sorted(seen)]


def write_probes(folder, probe_rows):
    with open(folder / "probes.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_ms", "probe_A", "probe_B", "probe_C"])
        for t, *vals in probe_rows:
            w.writerow([t, *("" if v != v else round(v, 4) for v in vals)])


def read_probes(folder):
    path = folder / "probes.csv"
    if not path.exists():
        return []
    with open(path, newline="") as f:
        return [(int(r["t_ms"]), *(float(r[k]) if r[k] != "" else float("nan") for k in ("probe_A", "probe_B", "probe_C")))
                for r in csv.DictReader(f)]


def latest_probe(probe_rows, t_ms, max_age_ms=2000):
    """Newest probe reading at or before t_ms, if it is recent enough."""
    best = None
    for row in probe_rows:
        if row[0] <= t_ms:
            best = row
        else:
            break
    return best if best and t_ms - best[0] <= max_age_ms else None


# ---------------------------------------------------------------- current node (Supabase)
def ntp_offset_ms(host="pool.ntp.org"):
    """Internet time minus laptop time, in ms. None if it cannot be measured."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(3)
            t0 = time.time()
            s.sendto(b"\x1b" + 47 * b"\0", (host, 123))
            reply = s.recv(48)
            t3 = time.time()
        def stamp(i):
            sec, frac = struct.unpack_from("!II", reply, i)
            return sec - 2208988800 + frac / 2**32
        return round(((stamp(32) - t0) + (stamp(40) - t3)) / 2 * 1000)
    except OSError:
        return None


def supabase_get(query):
    cfg = json.loads((HERE / "supabase_secrets.json").read_text())
    url = f"{cfg['url'].rstrip('/')}/rest/v1/current_readings?{query}"
    headers = {"apikey": cfg["secret_key"]}
    if cfg["secret_key"].startswith("eyJ"):  # old-style service_role key
        headers["Authorization"] = "Bearer " + cfg["secret_key"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=15) as r:
        return json.load(r)


def fetch_rows(start_ms, end_ms):
    return supabase_get("select=boot_id,seq,t_first_utc_ms,samples,rssi&node_id=eq.2"
                        f"&t_first_utc_ms=gte.{start_ms - 2000}&t_first_utc_ms=lt.{end_ms + 1000}"
                        "&order=t_first_utc_ms&limit=1000")


def fetch_latest():
    return supabase_get("select=boot_id,seq,t_first_utc_ms,samples,rssi&node_id=eq.2&order=t_first_utc_ms.desc&limit=1")


def samples_from_rows(rows, start_ms):
    """Place the current node's rows on the trial. Returns ({index: (t_ms, values, rssi)}, boots seen)."""
    unique = {(r["boot_id"], r["seq"]): r for r in rows}  # resent rows are kept once
    boots = {}
    for (boot, seq), r in unique.items():
        for i, v in enumerate(r["samples"]):
            t = r["t_first_utc_ms"] + i * 100 - start_ms
            v = float("nan") if v is None else v  # a clipped window is sent as null
            boots.setdefault(boot, {})[seq * len(r["samples"]) + i] = (t, [v], r["rssi"])
    out, best = {}, {}
    for boot, stream in boots.items():
        inside = [g for g, (t, _, _) in stream.items() if 0 <= t < TRIAL_S * 1000]
        if len(inside) > len(best):
            first = min(inside)
            best, out = inside, {g - first: s for g, s in stream.items() if 0 <= g - first < STEPS}
    return out, len(boots)


def wait_for_current(start_ms, wait_s, fetch=fetch_rows, sleep=time.sleep, clock=time.monotonic, on_progress=None):
    """Fetch until all 600 samples are there or `wait_s` has passed. `on_progress` (optional) is told ("current", samples=n)."""
    end = clock() + wait_s
    samples, boots = {}, 0
    while True:
        try:
            samples, boots = samples_from_rows(fetch(start_ms, start_ms + TRIAL_S * 1000), start_ms)
        except (OSError, ValueError, KeyError) as e:
            print("  Supabase fetch failed:", e)
        if on_progress:
            on_progress("current", samples=len(samples))
        if len(samples) >= STEPS or clock() >= end:
            return samples, boots
        print(f"  current: {len(samples)}/{STEPS} samples, waiting...")
        sleep(5)


# ---------------------------------------------------------------- files
def write_raw(folder, node, samples):
    name, _, names, _ = NODES[node]
    with open(folder / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample", "t_ms", *names, "rssi"])
        for k in sorted(samples):
            t, values, rssi = samples[k]
            w.writerow([k, round(t), *values, rssi])


def read_raw(folder, node):
    name, _, names, _ = NODES[node]
    path = folder / f"{name}.csv"
    if not path.exists():
        return {}
    with open(path, newline="") as f:
        return {int(r["sample"]): (float(r["t_ms"]), [float(r[n]) for n in names], int(r["rssi"]))
                for r in csv.DictReader(f)}


def write_line_file(folder, data, probe_rows=()):
    """One line per 100 ms step. Raw values only: no offsets or calibration."""
    header = ["step", "t_ms", "temperature", "rh",
              "probe_A", "probe_A_age_ms", "probe_B", "probe_B_age_ms", "probe_C", "probe_C_age_ms",
              "current_rms", "airflow", "vib_rms_of_step", "vib_first_x",
              "complete_ambient", "complete_probes", "complete_current", "complete_airflow", "complete_vibration"]
    with open(folder / "line.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for k in range(STEPS):
            amb, cur, air = (data.get(n, {}).get(k) for n in (1, 2, 4))
            pr = latest_probe(probe_rows, k * 100) if probe_rows else None
            pvals = [v for t, *vs in [pr] for v in vs] if pr else []
            probe_cells = []
            for i in range(3):
                ok = pr is not None and pr[1 + i] == pr[1 + i]
                probe_cells += [round(pr[1 + i], 4) if ok else "", k * 100 - pr[0] if ok else ""]
            probes_ok = pr is not None and all(v == v for v in pvals)
            vib = [data.get(3, {}).get(10 * k + i) for i in range(10)]
            vib_ok = all(vib)
            rms = (sum(sum(x * x for x in s[1]) for s in vib) / 10) ** 0.5 if vib_ok else ""
            w.writerow([k, k * 100,
                        *(amb[1] if amb else ["", ""]),
                        *probe_cells,
                        cur[1][0] if cur else "", air[1][0] if air else "",
                        round(rms, 3) if vib_ok else "", vib[0][1][0] if vib[0] else "",
                        int(bool(amb)), int(probes_ok), int(bool(cur)), int(bool(air)), int(vib_ok)])


def check(data, expected_nodes, t4a):
    """Print received vs expected; return True if the trial is complete."""
    complete = True
    for n in expected_nodes:
        name, rate, _, _ = NODES[n]
        got, want = len(data.get(n, {})), TRIAL_S * rate
        note = ""
        if t4a and got:
            # the fake value is a counter; node 2's counts from power-up, the others from START (from 0)
            s = data[n]
            base = s[min(s)][1][0] - min(s) if n == 2 else 0
            wrong = sum(1 for k, v in s.items() if v[1][0] != base + k)
            note = f", wrong counter values: {wrong}"
            complete &= wrong == 0
        print(f"  {name:9s} {got}/{want} samples, missing {want - got}{note}")
        complete &= got == want
    return complete


# ---------------------------------------------------------------- connection check
def check_node_link(port, node, n=10, wait=2.5, clock=time.monotonic):
    """Send n numbered commands to an ESP-NOW node; it echoes each. Returns [(round trip ms, rssi, status or None, latest readings or None, payload bytes)]."""
    port.reset_input_buffer()
    port.write(f"c {node} {n}\n".encode())
    echoes, end = [], clock() + wait
    while clock() < end:
        line = port.readline().decode("ascii", "replace").strip()
        if line.startswith("E,"):
            p = line.split(",")
            if len(p) in (6, 7) and int(p[1]) == node:
                status, live = None, None
                plen = len(p[6]) // 2 if len(p) == 7 else 0  # bytes of status + readings in the reply
                if plen == struct.calcsize(ECHO_FORMAT):
                    raw = bytes.fromhex(p[6])
                    status = dict(zip(STATUS_FIELDS, struct.unpack_from(STATUS_FORMAT, raw)))
                    live = list(struct.unpack_from("<6f", raw, struct.calcsize(STATUS_FORMAT)))
                echoes.append((int(p[5]) / 1000, int(p[4]), status, live, plen))
        elif line.startswith("ERR"):
            print("  receiver:", line)
    return echoes


def diagnose_node(node, trial_id, status, got, age_s, answered=False, aborted=False):
    """Why was this node's data missing from the last trial? One sentence. `status` is its echo report."""
    name = NODES[node][0]
    expected = TRIAL_S * NODES[node][1] // PER_PACKET[node]
    if status is None and answered:
        return (f"{name}: it answers the check but sends no status report, so the cause cannot be told. "
                "Reflash the receiver and this node with the latest sketches.")
    if status is None:
        return f"{name}: no answer, so it cannot say what happened. It is off, out of range or not running this sketch."
    if status["uptime_ms"] / 1000 < age_s:
        return (f"{name}: RESTARTED since the trial began (up {status['uptime_ms'] / 1000:.0f} s, trial was {age_s:.0f} s ago). "
                "Power loss or reset; it lost that trial.")
    if status["last_start_trial"] != trial_id:
        last = "none" if status["last_start_trial"] == 0xFFFF else status["last_start_trial"]
        return (f"{name}: FAILED TO RECEIVE START. It never accepted trial {trial_id} (last START it accepted: {last}). "
                "START has no retry: check the antenna and distance, then run a new trial.")
    if status["packets_made"] < expected:
        if aborted and not status["running"]:
            return f"{name}: you aborted this trial; it stopped after {status['packets_made']} of {expected} packets. Nothing wrong."
        what = "is still recording" if status["running"] else "stopped early (ABORT?)"
        return f"{name}: it got START but made only {status['packets_made']} of {expected} packets and {what}."
    if status["packets_acked"] < status["packets_made"]:
        return (f"{name}: FAILED TO SEND. It made {status['packets_made']} packets but the receiver acknowledged only "
                f"{status['packets_acked']} ({status['waiting']} still waiting, {status['dropped']} dropped, "
                f"{status['send_fail']} failed attempts). Radio link too weak or blocked.")
    if got < expected:
        return (f"{name}: it sent all {status['packets_made']} packets and the receiver acknowledged them, but the logger saved "
                f"only {got}. They arrived after the logger stopped listening, or were lost between the receiver and the laptop "
                "(check the USB cable and the receiver's Q line).")
    return f"{name}: nothing wrong found; all {got} packets were received."


def diagnose_current(trial, fetch=fetch_rows):
    """Same question for the Wi-Fi current node, answered from Supabase."""
    try:
        samples, boots = samples_from_rows(fetch(trial["start_utc_ms"], trial["start_utc_ms"] + TRIAL_S * 1000), trial["start_utc_ms"])
    except (OSError, ValueError, KeyError) as e:
        return f"current: Supabase not reachable ({e}), so it cannot be checked."
    got = len(samples)
    if got == 0:
        return ("current: NO ROWS reached Supabase during the trial. The node was off, had no Wi-Fi or internet, "
                "or restarted (rows still in its memory are lost).")
    if boots > 1:
        return "current: RESTARTED during the trial (rows from two power-ups)."
    if got >= STEPS:
        return (f"current: all {STEPS} samples are in Supabase now; they were just late. "
                "Run --refetch <trial folder> to add them.")
    return (f"current: only {got} of {STEPS} samples arrived. Wi-Fi or internet dropped part of the trial; "
            "if the node is still on, the rest may arrive later (--refetch).")


def format_live(node, v):
    """One line of latest (raw, uncalibrated) readings for a node's echo values."""
    if node == 1:
        return f"temperature {v[0]:6.2f} C   RH {v[1]:5.1f} %   probe {probe_name('A')} {v[2]:6.2f}  {probe_name('B')} {v[3]:6.2f}  {probe_name('C')} {v[4]:6.2f} C"
    if node == 3:
        return "   ".join(f"{a} {x:7.0f} counts ({x / COUNTS_PER_G:6.3f} g)" for a, x in zip(("ax", "ay", "az"), v[:3]))
    if node == 4:
        return f"airspeed {v[0]:6.2f} m/s   (sensor {v[1]:5.3f} V)"
    return f"value {v[0]:g}"


def live_view(port, nodes, fetch=fetch_latest, refresh_s=1.0, rounds=None):
    """Show the latest reading of each node until Ctrl+C. Needs no trial. Values are raw."""
    print("  Live readings (raw, not calibrated). Press Ctrl+C to stop.")
    n = 0
    try:
        while rounds is None or n < rounds:
            n += 1
            stamp = datetime.now().strftime("%H:%M:%S")
            for node in nodes:
                name = NODES[node][0]
                if node == 2:
                    try:
                        rows = fetch()
                        vals = rows[0].get("samples") or []
                        age = (time.time() * 1000 - rows[0]["t_first_utc_ms"]) / 1000
                        last_v = "CLIPPED (check the wiring)" if vals and vals[-1] is None else (f"{vals[-1]:.3f} A" if vals else "")
                        txt = (f"current {last_v}   (row {age:.0f} s old, Wi-Fi, RSSI {rows[0]['rssi']} dBm)"
                               if rows and vals else "no rows yet")
                    except (OSError, ValueError, KeyError, IndexError) as e:
                        txt = f"Supabase not reachable ({e})"
                else:
                    echoes = check_node_link(port, node, n=2, wait=0.7)
                    got = next((e for e in reversed(echoes) if e[3]), None)
                    if got:
                        txt = f"{format_live(node, got[3])}   (RSSI {got[1]} dBm)"
                    elif echoes:
                        txt = (f"ANSWERS, but its reply carries {echoes[-1][4]} bytes of readings (expected "
                               f"{struct.calcsize(ECHO_FORMAT)}). Reflash the receiver and this node with the latest sketches.")
                    else:
                        txt = "NO REPLY"
                print(f"  {stamp}  {name:9s} {txt}")
            time.sleep(refresh_s)
    except KeyboardInterrupt:
        print("\n  Live view stopped.")


INVALID = "INVALID"  # trials that are incomplete, aborted or undone are moved into this folder next to the data


def load_last_trial(out_dir):
    """Newest trial's metadata (in the data folder or in INVALID), for diagnosing after the logger was restarted."""
    out = Path(out_dir)
    found = []
    for pat in ("trial_*/metadata.json", f"{INVALID}/trial_*/metadata.json",
                "*/trial_*/metadata.json", f"*/{INVALID}/trial_*/metadata.json"):  # the data folder and its unit folders
        found += list(out.glob(pat))
    if not found:
        return None
    newest = max(found, key=lambda f: f.parent.name)
    meta = json.loads(newest.read_text())
    meta["folder"] = str(newest.parent)
    return meta


def move_invalid(folder, reason, by):
    """Move a trial folder into <data folder>/INVALID and record why in its metadata.json. Returns the new path,
    or None if the folder was empty (it is then just removed). Nothing is ever deleted."""
    folder = Path(folder)
    if not folder.exists():
        return None
    if not any(folder.iterdir()):
        folder.rmdir()
        return None
    inv = folder.parent if folder.parent.name == INVALID else folder.parent / INVALID
    dest = inv / folder.name
    if dest != folder:
        inv.mkdir(exist_ok=True)
        n = 2
        while dest.exists():
            dest = inv / f"{folder.name}_{n}"
            n += 1
        shutil.move(str(folder), str(dest))
    mf = dest / "metadata.json"
    meta = json.loads(mf.read_text()) if mf.exists() else {}
    meta.update(invalid=True, invalid_reason=reason, invalid_by=by, invalid_at=datetime.now().isoformat(timespec="seconds"))
    mf.write_text(json.dumps(meta, indent=2))
    return dest


def restore_valid(folder):
    """Move a trial from INVALID back into the data folder (used when a refetch makes it complete)."""
    folder = Path(folder)
    if folder.parent.name != INVALID:
        return folder
    dest = folder.parent.parent / folder.name
    n = 2
    while dest.exists():
        dest = folder.parent.parent / f"{folder.name}_{n}"
        n += 1
    shutil.move(str(folder), str(dest))
    mf = dest / "metadata.json"
    meta = json.loads(mf.read_text())
    for k in ("invalid_reason", "invalid_by", "invalid_at"):
        meta.pop(k, None)
    meta.update(invalid=False, restored_at=datetime.now().isoformat(timespec="seconds"))
    mf.write_text(json.dumps(meta, indent=2))
    return dest


# ---------------------------------------------------------------- unit folders
TRIALS_PER_VISIT = 20  # healthy visit
TRIALS_PER_PHASE = 20  # injection phase: pre and post
TRIALS_PER_RECOVERY = 10  # injection phase: recovery (descriptive only, no hypothesis test)
STATIC_FIELDS = ("unit_type", "location")  # properties of the unit: the earlier answers are offered again


def sanitize_unit_id(raw):
    """Folder-safe unit_id, or None when it is empty or not allowed."""
    uid = re.sub(r"\s+", "_", raw.strip())
    if not uid or not re.fullmatch(r"[A-Za-z0-9._-]+", uid) or uid.upper() == INVALID or uid.lower().startswith("trial_") \
            or uid in (".", ".."):
        return None
    return uid


def find_unit_dir(base, uid):
    """The unit's folder. A folder that differs only in letter case is reused (Windows treats them as one)."""
    base = Path(base)
    if base.exists():
        for d in base.iterdir():
            if d.is_dir() and d.name.lower() == uid.lower():
                return d
    return base / uid


def scan_unit(unit_dir):
    """Every trial of the unit (data folder and INVALID) as dicts: the metadata plus folder, name and invalid flag."""
    unit_dir = Path(unit_dir)
    entries = []
    for pat, inv in (("trial_*/metadata.json", False), (f"{INVALID}/trial_*/metadata.json", True)):
        for mf in unit_dir.glob(pat):
            try:
                meta = json.loads(mf.read_text())
            except (OSError, ValueError):
                continue
            meta.update(folder=str(mf.parent), name=mf.parent.name, invalid=inv or bool(meta.get("invalid")))
            entries.append(meta)
    entries.sort(key=lambda m: m["name"])
    return entries


def group_key(meta):
    return (str(meta.get("visit_id") or "?"), str(meta.get("phase") or "-"), str(meta.get("fault_type") or "-"))


def expected_trials(phase):
    phase = str(phase or "").strip().lower()
    if phase in ("", "-", "normal", "healthy"):
        return TRIALS_PER_VISIT
    return TRIALS_PER_RECOVERY if phase == "recovery" else TRIALS_PER_PHASE


def renumber_pairs(unit_dir):
    """Set pair_id from the recording order: the k-th valid pre trial and the k-th valid post trial of a fault are pair k.
    Healthy, recovery and invalid trials get a blank pair_id. Only pair_id is changed. Returns {trial name: pair_id}."""
    counts, ids = {}, {}
    for e in scan_unit(unit_dir):  # oldest first
        phase = str(e.get("phase") or "").strip().lower()
        pair = ""
        if phase in ("pre", "post") and not e["invalid"] and e.get("complete", True):
            key = (phase, str(e.get("fault_type") or "").strip().lower())
            counts[key] = counts.get(key, 0) + 1
            pair = str(counts[key])
        ids[e["name"]] = pair
        mf = Path(e["folder"]) / "metadata.json"
        meta = json.loads(mf.read_text())
        if meta.get("pair_id", "") != pair:
            meta["pair_id"] = pair
            mf.write_text(json.dumps(meta, indent=2))
    return ids


def count_valid(unit_dir, meta):
    """Valid (complete, not in INVALID) trials already saved for this visit, phase and fault type."""
    key = group_key(meta)
    return sum(1 for e in scan_unit(unit_dir) if group_key(e) == key and not e["invalid"] and e.get("complete", True))


def print_unit_summary(entries):
    groups = {}
    for e in entries:
        groups.setdefault(group_key(e), []).append(e)
    print(f"  Already saved for this unit: {sum(1 for e in entries if not e['invalid'])} valid, "
          f"{sum(1 for e in entries if e['invalid'])} in {INVALID}.")
    for key in sorted(groups, key=lambda k: groups[k][0]["name"]):
        g = groups[key]
        valid = sum(1 for e in g if not e["invalid"])
        day = lambda e: datetime.strptime(e["name"][6:14], "%Y%m%d").strftime("%Y-%m-%d") if re.fullmatch(r"trial_\d{8}_\d{6}.*", e["name"]) else "?"
        days = sorted({day(e) for e in g})
        print(f"    visit {key[0]}  phase {key[1]}  fault {key[2]}: {valid} valid, {len(g) - valid} invalid  ({', '.join(days)})")


def next_visit_id(entries):
    nums = [int(m["visit_id"]) for m in entries if str(m.get("visit_id", "")).isdigit()]
    return str(max(nums) + 1) if nums else "1"


def unit_setup(args):
    """Ask for the unit_id, switch the data folder to <base>/<unit_id>, report earlier sessions, ask the other details.
    Returns the metadata template for this unit's trials."""
    base = Path(args.base_out)
    while True:
        raw = args.unit_id if args.unit_id else input("unit_id (e.g. AC-07; Enter = blank, saves in the data folder itself): ")
        from_cli, args.unit_id = bool(args.unit_id), None  # the command-line value is used once
        if not raw.strip():  # blank: no unit folder, trials go straight into the data folder
            args.out = str(base)
            print(f"  No unit_id: trials are saved in {base}")
            meta = {"unit_id": "", "session_id": f"{datetime.now():%Y%m%d_%H%M%S}"}
            if args.no_prompt:
                return meta
            for k in META_FIELDS:
                if k not in meta:
                    meta[k] = input(f"{k} (Enter = blank): ").strip()
            return meta
        uid = sanitize_unit_id(raw)
        if uid:
            break
        print("  The unit_id must use only letters, digits, '.', '_' and '-' (no spaces or other symbols), "
              f"and may not be '{INVALID}' or start with 'trial_'.")
        if from_cli:
            raise SystemExit(1)
    unit_dir = find_unit_dir(base, uid)
    if unit_dir.name != uid:
        print(f"  Using the existing folder {unit_dir.name} (same name, different letter case).")
        uid = unit_dir.name
    entries = scan_unit(unit_dir) if unit_dir.exists() else []
    unit_dir.mkdir(parents=True, exist_ok=True)
    args.out = str(unit_dir)
    renumber_pairs(unit_dir)  # also fixes pair_id in trials saved earlier
    session_id = f"{datetime.now():%Y%m%d_%H%M%S}"
    meta = {"unit_id": uid, "session_id": session_id}
    last = entries[-1] if entries else {}
    default_visit, continuing = "1", False
    if entries:
        print(f"  Unit {uid}: folder {unit_dir} already exists.")
        print_unit_summary(entries)
        default_visit = next_visit_id(entries)
        if not args.no_prompt:
            ans = input(f"  Continue the last visit ({last.get('visit_id') or '?'}) = c, or start a new visit ({default_visit}) = n? [n]: ").strip().lower()
            if ans == "c":
                continuing, default_visit = True, str(last.get("visit_id") or default_visit)
    else:
        print(f"  New unit {uid}: folder created at {unit_dir}")
    if args.no_prompt:
        meta["visit_id"] = default_visit
        return meta
    for k in META_FIELDS:
        if k == "unit_id":
            continue
        if k == "visit_id":
            default = default_visit
        elif k in STATIC_FIELDS or continuing:
            default = str(last.get(k) or "")
        else:
            default = ""
        shown = f" [{default}]" if default else ""
        answer = input(f"{k}{shown} (Enter = {'keep' if default else 'blank'}): ").strip()
        meta[k] = answer or default
        if k in STATIC_FIELDS and last.get(k) and meta[k] != str(last[k]):
            print(f"    Note: {k} was '{last[k]}' in the earlier session of this unit.")
    return meta


def show_metadata(meta, out_dir):
    """Print the details that the next trial will be saved with, so a wrong entry is seen before recording."""
    print("\n  Metadata for the next trial:")
    if not meta:
        print("    none (test run without units)")
    for k in (["session_id"] if meta else []) + META_FIELDS:
        if meta:
            print(f"    {k:22s} {meta.get(k) or '(blank)'}")
    print(f"    {'data folder':22s} {out_dir}")
    if meta.get("unit_id"):
        print(f"    {'valid trials so far':22s} {count_valid(out_dir, meta)} of {expected_trials(meta.get('phase'))}")


def reopen(port, wait_s=60):
    """Open the receiver's COM port again after the cable was pulled. Returns True when it is back."""
    if isinstance(port, NoPort):
        return True
    try:
        port.close()
    except OSError:
        pass
    print(f"  Receiver connection lost. Plug it back in; trying for up to {wait_s} s...")
    end = time.time() + wait_s
    while time.time() < end:
        try:
            port.open()
            time.sleep(2)  # the board restarts when the port opens
            port.reset_input_buffer()
            print("  Receiver reconnected.")
            return True
        except OSError:
            time.sleep(1)
    print("  Could not reopen the receiver. Quit and start the logger again.")
    return False


def check_connections(port, nodes, fetch=fetch_latest, n=10, last=None, fetch_window=fetch_rows, on_result=None):
    """Print one line per node. Returns True if every node is OK.
    `last` = the previous trial (dict) when it was incomplete: each node then also says why it failed.
    `on_result` (optional) gets one dict per node as soon as it is known."""
    def tell(node, verdict, rssi=None, live=None, reason=None):
        if on_result:
            on_result({"node": node, "verdict": verdict, "rssi": rssi, "live": live, "reason": reason})

    all_ok = True
    reasons = []
    age_s = (time.time() * 1000 - last["start_utc_ms"]) / 1000 if last else 0
    for node in nodes:
        name = NODES[node][0]
        if node == 2:
            try:
                rows = fetch()
                offset = ntp_offset_ms() or 0
            except (OSError, ValueError, KeyError) as e:
                print(f"  {name:9s} Supabase not reachable: {e}")
                all_ok = False
                tell(node, "UNREACHABLE")
                continue
            if not rows:
                print(f"  {name:9s} NO DATA: the table has no rows")
                all_ok = False
                tell(node, "NO DATA")
                continue
            age = (time.time() * 1000 + offset - rows[0]["t_first_utc_ms"]) / 1000
            ok = age < 10
            print(f"  {name:9s} {'OK' if ok else 'NO RECENT ROWS'}: newest row {age:.0f} s old, RSSI {rows[0]['rssi']} dBm (Wi-Fi)")
            all_ok &= ok
            if last and 2 in last.get("missing_nodes", []):
                if last.get("aborted"):
                    reasons.append("current: you aborted this trial. The Wi-Fi node cannot hear ABORT and keeps uploading, so its rows are not a fault.")
                elif last.get("receiver_lost"):
                    reasons.append("current: the receiver connection was lost during the trial, so the logger stopped early. Not a Wi-Fi fault.")
                else:
                    reasons.append(diagnose_current(last, fetch_window))
            tell(node, "OK" if ok else "NO RECENT ROWS", rows[0]["rssi"], (rows[0].get("samples") or [])[-1:],
                 reasons[-1] if last and 2 in last.get("missing_nodes", []) else None)
        else:
            echoes = check_node_link(port, node, n)
            got = len(echoes)
            report = next((e[2] for e in reversed(echoes) if e[2]), None)
            verdict = "OK" if got >= n - 1 else ("WEAK" if got else "NO REPLY")
            detail = f", round trip {sum(e[0] for e in echoes) / got:.1f} ms, RSSI {round(sum(e[1] for e in echoes) / got)} dBm" if got else ""
            print(f"  {name:9s} {verdict}: {got}/{n} replies{detail}")
            all_ok &= verdict == "OK"
            if last and node in last.get("missing_nodes", []):
                if last.get("receiver_lost"):
                    reasons.append(f"{name}: the receiver's USB connection was lost during the trial, so the logger stopped saving. Not a node fault.")
                else:
                    reasons.append(diagnose_node(node, last["trial_id"], report, last["packets_received"].get(str(node), 0), age_s,
                                                 answered=got > 0, aborted=bool(last.get("aborted"))))
            tell(node, verdict, round(sum(e[1] for e in echoes) / got) if got else None,
                 next((e[3] for e in reversed(echoes) if e[3]), None),
                 reasons[-1] if last and node in last.get("missing_nodes", []) else None)
    if reasons:
        print(f"\n  Why the last trial (id {last['trial_id']}) was incomplete:")
        for r in reasons:
            print("   -", r)
        if sum("FAILED TO RECEIVE START" in r for r in reasons) >= 2:
            print("   Several nodes missed START at once, so suspect the receiver: wrong COM port, old sketch, "
                  "or it did not send START.")
    if last and last.get("sensor_problems"):
        when = datetime.fromtimestamp(last["start_utc_ms"] / 1000).strftime("%H:%M:%S")
        print(f"\n  Last trial (id {last['trial_id']}, started {when}) had sensor problems. "
              "This is about that trial's data, not the connection now:")
        for pr in last["sensor_problems"]:
            print("   -", pr)
    print("\n  Connection now: all nodes OK." if all_ok else "\n  Connection now: fix the nodes above before starting a trial.")
    return all_ok


def sensor_problems(data, probe_rows, nodes):
    """Sensors that returned invalid (NaN) readings. Returns (messages, failed).
    More than 10 % invalid, or a probe with no valid reading at all, makes the trial incomplete."""
    problems, failed = [], False
    for n in nodes:
        name, rate, names, _ = NODES[n]
        s = data.get(n, {})
        for i, col in enumerate(names):
            bad = sum(1 for v in s.values() if v[1][i] != v[1][i])
            if bad:
                frac = bad / (TRIAL_S * rate)
                fail = frac > 0.10
                problems.append(f"{name} {col}: {bad} invalid readings ({frac:.0%})" + (" - sensor not working" if fail else ""))
                failed |= fail
    s = data.get(3, {}) if 3 in nodes else {}
    if s:  # vibration: a frozen sensor repeats the same reading; a failed I2C read keeps the previous one
        rows = [s[k][1] for k in sorted(s)]
        same = sum(1 for a, b in zip(rows, rows[1:]) if a == b)
        if same / max(len(rows) - 1, 1) > 0.5:
            problems.append(f"vibration: {same} of {len(rows) - 1} readings repeat the previous one - sensor frozen or not reading (check wiring)")
            failed = True
        sat = sum(1 for r in rows for x in r if abs(x) >= 32760)
        if sat:
            problems.append(f"vibration: {sat} readings at the 16-bit limit (check the sensor and its range)")
        if all(x == 0 for r in rows for x in r):
            problems.append("vibration: all readings are exactly 0 - sensor not reading")
            failed = True
    s = data.get(4, {}) if 4 in nodes else {}
    if s:  # airflow: more than 31.2 m/s means the pin went above 2.6 V (divider or wiring fault)
        over = sum(1 for v in s.values() if v[1][0] > 31.2)
        if over:
            frac = over / (TRIAL_S * 10)
            problems.append(f"airflow: {over} readings above 31 m/s ({frac:.0%}) - the pin voltage is too high, check the divider and wiring"
                            + (" - sensor not working" if frac > 0.10 else ""))
            failed |= frac > 0.10
    if 1 in nodes and data.get(1):
        for i, probe in enumerate("ABC"):
            valid = sum(1 for r in probe_rows if r[1 + i] == r[1 + i])
            if valid == 0:
                problems.append(f"probe {probe_name(probe)}: NO valid readings - check its wiring and its address in the sketch")
                failed = True
            elif valid < TRIAL_S:
                bad = TRIAL_S - valid
                fail = bad / TRIAL_S > 0.10
                problems.append(f"probe {probe_name(probe)}: only {valid} of {TRIAL_S} readings valid" + (" - sensor not working" if fail else ""))
                failed |= fail
    return problems, failed


def summarize_real(data, nodes):
    """Quick look at real (not counter) data so a sensor that reads nonsense is noticed at once."""
    for n in nodes:
        name, _, names, _ = NODES[n]
        s = data.get(n, {})
        if not s:
            continue
        for i, col in enumerate(names):
            vals = [v[1][i] for v in s.values()]
            good = [v for v in vals if v == v]
            if not good:
                print(f"  {name:9s} {col}: no valid readings")
                continue
            mean = sum(good) / len(good)
            sd = (sum((v - mean) ** 2 for v in good) / len(good)) ** 0.5
            unit = f" ({mean / COUNTS_PER_G:.3f} g)" if n == 3 else ""
            print(f"  {name:9s} {col:11s} mean {mean:9.3f}{unit}  sd {sd:7.3f}  min {min(good):9.3f}  max {max(good):9.3f}"
                  f"  invalid {len(vals) - len(good)}")


class NoPort:
    """Stand-in when only the Wi-Fi current node is used: nothing to send, nothing to read."""
    def reset_input_buffer(self): pass
    def write(self, b): pass
    def readline(self):
        time.sleep(0.05)
        return b""


# ---------------------------------------------------------------- one trial
def run_trial(port, args, meta, fetch=fetch_rows, abort=abort_key_pressed, on_progress=None):
    """Record one trial. `abort` says when to stop; `on_progress` (optional) is passed to collect and wait_for_current."""
    trial_id = int(time.time()) % 60000 + 1
    offset = ntp_offset_ms() if 2 in args.nodes else None
    if 2 in args.nodes and offset is None:
        print("  WARNING: could not reach internet time; using the laptop clock as it is.")
    if offset is not None and abs(offset) > 500:
        print(f"  WARNING: the laptop clock is {offset / 1000:+.1f} s from internet time. The logger corrects for it, "
              "but sync the Windows clock (Settings > Time > Sync now) when you can.")
    port.reset_input_buffer()
    port.write(f"s {trial_id}\n".encode())
    start_ms = round(time.time() * 1000) + (offset or 0)
    folder = Path(args.out) / f"trial_{datetime.now():%Y%m%d_%H%M%S}"  # created only when there is data to save
    print(f"  START sent (id {trial_id}). Press a (or Ctrl+C) to abort this trial.")

    state = {}
    packets, acks, dups = collect(port, trial_id, TRIAL_S + args.tail, fake=args.t4a, state=state, abort=abort, on_progress=on_progress)
    if state.get("aborted"):
        print("  ABORTED by the researcher. Sending ABORT to the nodes.")
        try:
            port.write(b"a\n")
        except OSError:
            pass
    if state.get("lost"):
        print(f"  RECEIVER CONNECTION LOST ({state['lost']}). Saving what was collected so far.")
    data = {n: samples_from_packets(packets, n) for n in args.nodes if n != 2}
    boots = 0
    if 2 in args.nodes:
        data[2], boots = wait_for_current(start_ms, 0 if state else args.current_wait, fetch, on_progress=on_progress)
    folder.mkdir(parents=True, exist_ok=False)
    for n in args.nodes:
        write_raw(folder, n, data[n])
    probe_rows = probes_from_packets(packets) if 1 in args.nodes else []
    if probe_rows:
        write_probes(folder, probe_rows)
    write_line_file(folder, data, probe_rows)

    ok = check(data, args.nodes, args.t4a) and not state
    problems = []
    if not args.t4a:
        summarize_real(data, args.nodes)
        if state:
            print("  Sensor checks skipped: the trial was cut short, so counts such as probe readings would be misleading.")
            sensors_failed = False
        else:
            problems, sensors_failed = sensor_problems(data, probe_rows, args.nodes)
        for pr in problems:
            print("  PROBLEM:", pr)
        if sensors_failed:
            ok = False
    if probe_rows:
        print(f"  probes    {len(probe_rows)} readings (about 60 expected)")
    if boots > 1:
        print("  The current node restarted during the trial.")
        ok = False
    no_ack = sorted(set(args.nodes) - {2} - set(acks))
    if no_ack:
        print(f"  No START reply from node(s) {no_ack}.")
    spread = (max(acks.values()) - min(acks.values())) / 1000 if len(acks) > 1 else None
    if spread is not None:
        print(f"  START spread: {spread:.2f} ms ({len(acks)} nodes answered; target under 50 ms)")
    received = {str(n): len({k for k in packets if k[0] == n}) for n in args.nodes if n != 2}
    short = [n for n in args.nodes if len(data.get(n, {})) < TRIAL_S * NODES[n][1]]
    meta.update(packets_received=received, missing_nodes=short, sensor_problems=problems, trial_id=trial_id, start_utc_ms=start_ms,
                aborted=bool(state.get("aborted")), receiver_lost=state.get("lost"), invalid=False,
                start_utc=datetime.fromtimestamp(start_ms / 1000, timezone.utc).isoformat(),
                start_spread_ms=spread, clock_offset_ms=offset, nodes=args.nodes, duplicates_removed=dups,
                current_boots=boots, probe_readings=len(probe_rows), fake_data=args.t4a, complete=bool(ok))
    (folder / "metadata.json").write_text(json.dumps(meta, indent=2))
    print(f"  {'COMPLETE' if ok else 'INCOMPLETE - repeat this trial. Type c to find out why.'} -> {folder}")
    if not ok and not getattr(args, "keep_incomplete", False):
        why = []
        if state.get("aborted"):
            why.append("aborted by the researcher")
        if state.get("lost"):
            why.append("receiver connection lost")
        why += [f"node {n} {len(data.get(n, {}))}/{TRIAL_S * NODES[n][1]} samples" for n in short]
        if boots > 1:
            why.append("current node restarted")
        why += problems
        new = move_invalid(folder, "; ".join(why) or "incomplete", "auto")
        if new:
            print(f"  Moved to {INVALID}: {new}")
            folder = new
    meta["pair_id"] = renumber_pairs(Path(args.out)).get(folder.name, "")
    if meta["pair_id"]:
        print(f"  pair_id {meta['pair_id']} ({meta.get('phase')}, {meta.get('fault_type')})")
    return folder, ok, meta


def refetch(folder, args, fetch=fetch_rows, on_progress=None):
    """Fetch the current rows again for a saved trial (the node may have uploaded them late)."""
    folder = Path(folder)
    meta = json.loads((folder / "metadata.json").read_text())
    if 2 not in meta["nodes"]:
        print("  This trial has no current node, so there is nothing to fetch.")
        return folder
    data = {n: read_raw(folder, n) for n in meta["nodes"]}
    new, boots = wait_for_current(meta["start_utc_ms"], args.current_wait, fetch, on_progress=on_progress)
    if len(new) <= len(data.get(2, {})):
        print("  Nothing new; files unchanged.")
        return folder
    old = folder / "current.csv"
    if old.exists():
        old.replace(folder / f"current_before_refetch_{datetime.now():%H%M%S}.csv")
    data[2] = new
    write_raw(folder, 2, new)
    probe_rows = read_probes(folder)
    write_line_file(folder, data, probe_rows)
    meta["current_boots"] = boots
    meta["missing_nodes"] = [n for n in meta["nodes"] if len(data.get(n, {})) < TRIAL_S * NODES[n][1]]
    cut_short = bool(meta.get("aborted") or meta.get("receiver_lost"))
    failed = False
    if not meta.get("fake_data") and not cut_short:  # late current rows do not repair a sensor that failed
        meta["sensor_problems"], failed = sensor_problems(data, probe_rows, meta["nodes"])
        for pr in meta["sensor_problems"]:
            print("  PROBLEM:", pr)
    meta["complete"] = bool(check(data, meta["nodes"], meta.get("fake_data", False)) and boots <= 1 and not failed and not cut_short)
    (folder / "metadata.json").write_text(json.dumps(meta, indent=2))
    print("  Updated:", "COMPLETE" if meta["complete"] else "still INCOMPLETE")
    if meta["complete"] and folder.parent.name == INVALID and meta.get("invalid_by") == "auto":
        folder = restore_valid(folder)
        print(f"  The trial is complete now, so it was moved back to {folder}")
    renumber_pairs(folder.parent.parent if folder.parent.name == INVALID else folder.parent)
    return folder


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="COM11", help="receiver's COM port")
    ap.add_argument("--out", default=str(HERE.parents[2] / "experiment" / "data"))
    ap.add_argument("--nodes", type=int, nargs="+", default=[1, 2, 3, 4], choices=[1, 2, 3, 4])
    ap.add_argument("--sensor", choices=list(SENSOR_NODES), help="test one sensor alone (real data), or espnow = ambient + vibration + airflow together without the Wi-Fi current node")
    ap.add_argument("--no-prompt", action="store_true", help="do not ask for the trial details (tests)")
    ap.add_argument("--t4a", action="store_true", help="fake counter data: also check the values")
    ap.add_argument("--tail", type=float, default=5, help="extra seconds after the 60-s trial")
    ap.add_argument("--current-wait", type=float, default=90, help="seconds to wait for late current rows")
    ap.add_argument("--check", action="store_true", help="check the connection to every node, then quit")
    ap.add_argument("--refetch", type=Path, help="fetch current data again for this trial folder")
    ap.add_argument("--keep-incomplete", action="store_true", help="leave incomplete trials in the data folder instead of moving them to INVALID")
    ap.add_argument("--unit-id", help="unit_id to log (trials go in <data folder>/<unit_id>/); asked for when omitted")
    args = ap.parse_args()
    args.base_out = args.out
    if args.sensor:
        args.nodes = list(SENSOR_NODES[args.sensor])
        args.no_prompt = True
        if args.out == ap.get_default("out"):
            args.out = str(HERE.parents[2] / "calibration" / "espnow" / "real_data_tests" / args.sensor)

    if 2 in args.nodes and not (HERE / "supabase_secrets.json").exists():
        ap.error("supabase_secrets.json is missing (copy supabase_secrets.example.json)")
    if args.refetch:
        return refetch(args.refetch, args)

    if args.nodes == [2]:  # the Wi-Fi node needs no receiver
        return session(NoPort(), args)
    import serial  # pyserial

    with serial.Serial(args.port, 115200, timeout=0.2) as port:
        time.sleep(2)  # the board may restart when the port opens
        return session(port, args)


def undo_last(trials):
    """Move the newest trial of this run that is still in the data folder to INVALID (asks first)."""
    mine = [t for t in trials if Path(t[0]).parent.name != INVALID]
    if not mine:
        print("  Nothing to undo: this run has no trial left in the data folder.")
        return
    entry = mine[-1]
    folder = Path(entry[0])
    if input(f"  Move {folder.name} to {INVALID}? (y/N): ").strip().lower() != "y":
        print("  Kept.")
        return
    reason = input("  Reason (Enter = blank): ").strip() or "undone by the researcher"
    new = move_invalid(folder, reason, "undo")
    renumber_pairs(folder.parent)
    if new:
        entry[0] = new
        print(f"  Moved to {new}")
    else:
        print("  The folder was empty, so it was removed.")


def refetch_last(trials, args):
    """Fetch the current node's rows again for the newest trial (it is moved back if that makes it complete)."""
    if trials:
        folder = Path(trials[-1][0])
    else:
        last = load_last_trial(args.out)
        if not last:
            print("  No trial to refetch.")
            return
        folder = Path(last["folder"])
    new = refetch(folder, args)
    if trials and new:
        trials[-1][0] = new


def session(port, args):
    args.base_out = getattr(args, "base_out", args.out)
    args.unit_id = getattr(args, "unit_id", None)
    last = load_last_trial(args.base_out)
    if last and last.get("complete", True):
        last = None
    if args.check:
        return check_connections(port, args.nodes, last=last)
    use_units = bool(args.unit_id) or not (args.t4a or args.no_prompt)  # test runs without --unit-id keep the plain data folder
    meta = unit_setup(args) if use_units else {}
    trials = []  # [folder, complete] of this run, newest last
    while True:
        unit = f"[unit {meta['unit_id']}] " if meta.get("unit_id") else ""
        cmd = input(f"\n{unit}Enter = start a trial, c = check connections, l = live readings, a = abort nodes, "
                    "u = undo last trial, r = refetch last trial, n = next unit, q = quit: ").strip().lower()
        if cmd == "q":
            break
        try:
            if cmd == "n":
                if use_units:
                    meta = unit_setup(args)
                else:
                    print("  Units are not used in this test run (start the logger with --unit-id to use them).")
            elif cmd == "c":
                check_connections(port, args.nodes, last=last)
                show_metadata(meta, args.out)
            elif cmd == "l":
                live_view(port, args.nodes)
            elif cmd == "a":
                port.write(b"a\n")
                print("  ABORT sent to all nodes. They stop recording and wait for the next START.")
            elif cmd == "u":
                undo_last(trials)
            elif cmd == "r":
                refetch_last(trials, args)
            else:
                folder, ok, info = run_trial(port, args, dict(meta))
                trials.append([folder, ok])
                last = None if ok else info
                if meta.get("unit_id"):
                    have, want = count_valid(args.out, info), expected_trials(info.get("phase"))
                    print(f"  Unit {meta['unit_id']}, visit {info.get('visit_id') or '?'}: {have} of {want} valid trials."
                          + ("  This visit is complete: n = next unit, q = quit." if have >= want else ""))
                if info.get("receiver_lost"):
                    reopen(port)
        except OSError as e:
            print(f"  Receiver connection problem: {e}")
            reopen(port)
    done = sum(1 for _, ok in trials if ok)
    invalid = sum(1 for f, _ in trials if Path(f).parent.name == INVALID)
    if trials:
        print(f"\n  This run: {len(trials)} trial(s), {done} complete, {invalid} in {INVALID}.")


if __name__ == "__main__":
    main()
