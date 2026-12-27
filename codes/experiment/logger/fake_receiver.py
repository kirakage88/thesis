"""A pretend receiver with four pretend nodes, for tests and `logger_server.py --simulate`. No hardware, no internet.

FakeReceiver stands in for the serial port and answers in the line format of espnow_test_receiver.ino.
All its readings are made up: never use them as thesis data.
"""
import math
import random
import struct
import time
from functools import partial

import trial_logger as tl


class Clock:
    """Real time, `speed` times faster."""
    def __init__(self, speed=1):
        self.speed, self.began = speed, time.monotonic()

    def now(self):
        return (time.monotonic() - self.began) * self.speed

    def sleep(self, seconds):
        time.sleep(seconds / self.speed)


class StepClock:
    """Time that moves only when someone waits, so a 60-s trial is instant and always the same."""
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds


def replacements(clock):
    """What to replace in trial_logger so that it runs on `clock` and never asks the internet for the time."""
    return {"collect": partial(tl.collect, clock=clock.now),
            "wait_for_current": partial(tl.wait_for_current, clock=clock.now, sleep=clock.sleep),
            "check_node_link": partial(tl.check_node_link, clock=clock.now),
            "ntp_offset_ms": lambda: 0}


class FakeReceiver:
    TIMEOUT = 0.2  # as the real port in trial_logger.main

    def __init__(self, clock, seed=1):
        self.clock, self.random = clock, random.Random(seed)
        self.lines = []  # (due time, line), oldest first
        self.next_status = 5.0
        self.trial, self.started, self.stopped = 0xFFFF, None, None
        self.plugged = self.is_open = True
        # things that can go wrong
        self.silent = set()  # nodes that never answer
        self.dropped = {}  # {node: packet numbers lost on the way}
        self.dead_probe = None  # "A", "B" or "C"
        self.frozen_vibration = False
        self.unplug_after = None  # seconds after START
        self.late_fetches = 0  # how many times Supabase has only half of the current rows
        self.current_off = False
        self.mute = False  # the port is open but the receiver sends no status lines

    # ---- the parts of a serial port that the logger uses
    def _alive(self):
        if self.started is not None and self.unplug_after is not None and self.clock.now() - self.started >= self.unplug_after:
            self.unplug_after = None
            self.unplug()
        if not self.plugged or not self.is_open:
            raise OSError("ClearCommError failed (pretend receiver unplugged)")

    def open(self):
        if not self.plugged:
            raise OSError("could not open port (pretend receiver unplugged)")
        self.is_open = True

    def close(self):
        self.is_open = False

    @property
    def in_waiting(self):
        self._alive()
        self._status()
        return sum(len(line) + 2 for due, line in self.lines if due <= self.clock.now())

    def reset_input_buffer(self):
        self._alive()
        self.lines = [x for x in self.lines if x[0] > self.clock.now()]

    def write(self, data):
        self._alive()
        for command in data.decode().split("\n"):
            word = command.split()
            if word[:1] == ["s"]:
                self._start(int(word[1]))
            elif word[:1] == ["c"]:
                self._check(int(word[1]), int(word[2]))
            elif word[:1] == ["a"]:
                self._say(self.clock.now(), "TX,ABORT,trial0,us0")
                self.lines = [x for x in self.lines if not x[1].startswith("D,")]
                self.stopped = self.clock.now()

    def readline(self):
        self._alive()
        now = self.clock.now()
        self._status()
        wait = self.lines[0][0] - now if self.lines else self.TIMEOUT
        if wait >= self.TIMEOUT:
            self.clock.sleep(self.TIMEOUT)
            self._alive()
            return b""
        if wait > 0:
            self.clock.sleep(wait)
            self._alive()  # pulled while waiting: an error, as with a real port
        return self.lines.pop(0)[1].encode() + b"\r\n"

    def _status(self):
        """The receiver's status line, every 5 s."""
        while self.next_status <= self.clock.now():
            if not self.mute:
                self._say(self.next_status, f"Q,{self.next_status * 1000:.0f},3,0")
            self.next_status += 5

    # ---- the cable
    def unplug(self):
        self.plugged = False  # may be called from another thread while the port is being read

    def plug(self):
        self.lines = []  # what was on the way while unplugged is gone
        self.plugged = True

    # ---- the nodes
    def _say(self, due, line):
        self.lines.append((due, line))
        self.lines.sort(key=lambda x: x[0])  # keeps the order of lines due at the same time

    def _live(self, node):
        """The six latest readings a node puts in its echo."""
        r = self.random.gauss
        return {1: [24 + r(0, .05), 55 + r(0, .2), 12 + r(0, .05), 8 + r(0, .05), 24 + r(0, .05), 0],
                3: [-8192 + r(0, 30), r(0, 30), r(0, 30), 0, 0, 0],
                4: [4 + r(0, .3), 0.35, 0, 0, 0, 0]}[node]

    def _payload(self, node, seq):
        _, rate, _, code = tl.NODES[node]
        count, r = tl.PER_PACKET[node], self.random.gauss
        if node == 1:
            values = [v for _ in range(count) for v in (24 + r(0, .05), 55 + r(0, .2))]
            probes = {p: base + r(0, .05) for p, base in zip("ABC", (12, 8, 24))}
            if self.dead_probe:
                probes[self.dead_probe] = math.nan
            return struct.pack(f"<{len(values)}f", *values) + struct.pack("<fffi", *probes.values(), seq * 1000 + 400)
        if node == 3:
            values = [0 if self.frozen_vibration else  # noise, gravity on X and a pretend 20 Hz blower on Z
                      round(r(0, 60) - 8192 * (axis == 0) + 150 * math.sin(2 * math.pi * 20 * (seq * count + i) / rate) * (axis == 2))
                      for i in range(count) for axis in range(3)]
        else:
            values = [max(0.0, 4 + r(0, .3)) for _ in range(count)]
        return struct.pack(f"<{len(values)}{code}", *values)

    def _start(self, trial):
        now = self.clock.now()
        self.lines = [x for x in self.lines if not x[1].startswith("D,")]  # a new START restarts the nodes
        self.trial, self.started, self.stopped = trial, now, None
        self._say(now, f"TX,START,trial{trial},us{now * 1e6:.0f}")
        for node, per in tl.PER_PACKET.items():
            if node in self.silent:
                continue
            due = now + 0.02 + node / 1000
            self._say(due, f"A,{node},{trial},{due * 1e6:.0f},-50,{due * 1e6:.0f}")
            every = per / tl.NODES[node][1]  # seconds per packet
            for seq in range(round(tl.TRIAL_S / every)):
                payload = self._payload(node, seq)
                if seq in self.dropped.get(node, ()):
                    continue
                due = now + (seq + 1) * every + 0.03 + node / 1000
                self.lines.append((due, f"D,{node},{trial},{seq},{due * 1e6:.0f},{-50 - node},{16 + len(payload)},"
                                        f"{seq * every * 1000:.0f},{per},{payload.hex()}"))
        self.lines.sort(key=lambda x: x[0])

    def _check(self, node, n):
        now = self.clock.now()
        if node in self.silent:
            return
        want = tl.TRIAL_S * tl.NODES[node][1] // tl.PER_PACKET[node]
        end = now if self.stopped is None else self.stopped
        made = 0 if self.started is None else min(want, int((end - self.started) * want / tl.TRIAL_S))
        running = int(self.started is not None and self.stopped is None and made < want)
        for seq in range(n):
            due = now + seq * 0.1 + 0.01
            status = struct.pack(tl.STATUS_FORMAT, int(due * 1000) + 3_600_000, self.trial, made, made, 0, 0, 0, running, 0)
            self._say(due, f"E,{node},{seq},{due * 1e6:.0f},{-50 - node},4200,{(status + struct.pack('<6f', *self._live(node))).hex()}")

    # ---- the current node, which goes through Supabase
    def rows(self, start_ms, end_ms):
        """Same rows as trial_logger.fetch_rows, one per second."""
        if self.current_off:
            return []
        rows = [{"boot_id": 1, "seq": s, "t_first_utc_ms": s * 1000 + 370, "rssi": -60,
                 "samples": [round(5 + 0.1 * math.sin(s + i / 10), 3) for i in range(10)]}
                for s in range((start_ms - 2000) // 1000, (end_ms + 1000) // 1000)]
        if self.late_fetches > 0:
            self.late_fetches -= 1
            return rows[:len(rows) // 2]
        return rows

    def latest_row(self):
        """Same as trial_logger.fetch_latest."""
        now = int(time.time() * 1000)
        return [] if self.current_off else self.rows(now - 1000, now)[-1:]
