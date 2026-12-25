"""Checks of compare_trials.py with pretend trials in temporary folders. Run: python test_compare_trials.py"""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import compare_trials as ct
import trial_logger as tl
from fake_receiver import FakeReceiver, StepClock, replacements

SETUP = {**dict.fromkeys(tl.META_FIELDS, ""), "unit_id": "TEST-1", "session_id": "20270104_080000", "visit_id": "1"}


class Now(str):
    """Stands in for datetime.now(), so that pretend trials made at the same moment get different folder names."""
    def __format__(self, spec):
        return f"20270104_0800{self!s}"

    def isoformat(self, timespec=None):
        return "2027-01-04T08:00:00"


def record(data, count, setup=SETUP, stop=False, unplug_after=None):
    """`count` pretend trials, saved by the terminal logger's own function. Returns their folders."""
    unit = Path(data) / setup["unit_id"]
    unit.mkdir(parents=True, exist_ok=True)
    folders = []
    for i in range(count):
        clock = StepClock()
        port = FakeReceiver(clock, seed=i + 1)
        port.unplug_after = unplug_after
        args = SimpleNamespace(out=str(unit), nodes=[1, 2, 3, 4], t4a=False, tail=5, current_wait=90)
        now = Now(f"{len(list(unit.glob('**/trial_*'))):02d}")
        times = SimpleNamespace(now=lambda: now, fromtimestamp=tl.datetime.fromtimestamp)
        with mock.patch.multiple(tl, **replacements(clock)), mock.patch.object(tl, "datetime", times), \
                contextlib.redirect_stdout(io.StringIO()):
            folders.append(tl.run_trial(port, args, dict(setup), fetch=port.rows, abort=lambda: stop and clock.now() > 20)[0])
    return folders


class Compare(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.ready = Path(tmp.name)
        record(cls.ready / "page", 10)
        record(cls.ready / "page", 1, stop=True)
        record(cls.ready / "page", 1, unplug_after=30)
        undone, = record(cls.ready / "page", 1)
        tl.move_invalid(undone, "test", "undo")
        record(cls.ready / "terminal", 3)
        record(cls.ready / "saved", 2, {**SETUP, "unit_id": "INJ-9", "phase": "pre", "fault_type": "loose_front_panel"})

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "check"
        shutil.copytree(self.ready, self.dir)

    def compare(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = ct.compare(self.dir / "page", self.dir / "terminal", self.dir / "saved")
        return result, out.getvalue()

    def first(self, which="page"):
        return ct.trials_in(self.dir / which)[0][0]

    def change(self, folder, **fields):
        mf = folder / "metadata.json"
        mf.write_text(json.dumps({**json.loads(mf.read_text()), **fields}))

    def fails(self, words):
        result, said = self.compare()
        self.assertEqual(result, "FAIL", said)
        self.assertIn(words, said)

    def test_pass(self):
        before = {p: p.read_bytes() for p in self.dir.rglob("*") if p.is_file()}
        result, said = self.compare()
        self.assertEqual(result, "PASS", said)
        self.assertIn("60 of 60 windows", said)
        self.assertEqual({p: p.read_bytes() for p in self.dir.rglob("*") if p.is_file()}, before)  # it only reads

    def test_not_finished(self):
        shutil.rmtree(self.dir / "terminal")
        shutil.rmtree(self.first())
        shutil.rmtree(self.dir / "page" / "TEST-1" / tl.INVALID)
        result, said = self.compare()
        self.assertEqual(result, "NOT FINISHED", said)
        for words in ("1 more complete trials from the page", "3 more complete trials with the terminal", "stopped", "undone"):
            self.assertIn(words, said)

    def test_nothing_recorded_yet(self):
        shutil.rmtree(self.dir)
        self.assertEqual(self.compare()[0], "NOT FINISHED")

    def test_old_invalid_folder_beside_the_units(self):
        """Trials once saved without a unit left an INVALID folder in the data folder itself. It is not a unit."""
        shutil.copytree(self.dir / "page" / "TEST-1" / tl.INVALID, self.dir / "saved" / tl.INVALID)
        result, said = self.compare()
        self.assertEqual(result, "PASS", said)

    def test_missing_file(self):
        (self.first() / "probes.csv").unlink()
        self.fails("missing ['probes']")

    def test_lost_sample(self):
        path = self.first() / "vibration.csv"
        path.write_text("\n".join(path.read_text().splitlines()[:-1]))
        self.fails("vibration.csv does not hold samples 0 to 5999")

    def test_other_columns(self):
        path = self.first() / "airflow.csv"
        path.write_text(path.read_text().replace("airflow", "speed", 1))
        self.fails("airflow.csv has other columns")

    def test_decimals_where_the_reference_has_none(self):
        path = self.first() / "vibration.csv"
        lines = path.read_text().splitlines()
        cells = lines[5].split(",")
        cells[2] += ".5"
        path.write_text("\n".join([*lines[:5], ",".join(cells), *lines[6:]]))
        self.fails("vibration.csv ax is not a whole number")

    def test_wrong_sampling_rate(self):
        path = self.first() / "ambient.csv"
        head, *rows = [line.split(",") for line in path.read_text().splitlines()]
        for r in rows:
            r[1] = str(int(r[1]) * 2)
        path.write_text("\n".join(",".join(r) for r in [head, *rows]))
        self.fails("ambient.csv covers 119.8 s")

    def test_metadata_type(self):
        self.change(self.first(), setpoint_meta=20)
        self.fails("setpoint_meta is saved as int")

    def test_metadata_fields(self):
        self.change(self.first(), note="x")
        self.fails("extra ['note']")

    def test_incomplete(self):
        self.change(self.first(), complete=False)
        self.fails("complete is False")

    def test_terminal_logger_changed(self):
        self.change(self.first("terminal"), visit_id=1)
        self.fails("visit_id is saved as int")

    def test_no_internet_time_and_a_refetched_trial_are_fine(self):
        self.change(self.first(), clock_offset_ms=None, restored_at="2027-01-04T08:02:00")
        shutil.copy(self.first() / "current.csv", self.first() / "current_before_refetch_080100.csv")
        result, said = self.compare()
        self.assertEqual(result, "PASS", said)

    def test_paired_trial_needs_its_number(self):
        self.change(self.first(), phase="pre", pair_id="")
        self.fails("without a pair_id")


if __name__ == "__main__":
    unittest.main()
