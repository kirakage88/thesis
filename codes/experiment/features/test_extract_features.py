"""Checks on made-up trials. Run: python test_extract_features.py

The made-up raw files are written with the logger's own writers, so their format is the real one.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "logger")]
import extract_features as ex  # noqa: E402
import trial_logger as tl  # noqa: E402

CFG = ex.load_config(HERE / "calibration.json")


def raw_for(value, key):
    """Raw reading that calibrates to `value`."""
    a, b = CFG["linear_fits"][key]
    return (value - a) / b


def make_trial(data, unit="S107-1", name="trial_20270104_090000", **meta):
    folder = data / unit / name
    folder.mkdir(parents=True)

    def samples(node, rows):
        tl.write_raw(folder, node, {k: (k * 1000 / tl.NODES[node][1], list(v), -50) for k, v in enumerate(rows)})

    samples(1, [[raw_for(27.0, "temperature"), raw_for(60.0, "rh")]] * 600)
    samples(2, [[raw_for(5.0 + 0.02 * (k / 10), "current")] for k in range(600)])  # rises 0.02 A/s
    samples(4, [[3.0 + (k % 2)] for k in range(600)])
    v = CFG["vibration"]
    rest = [v["offsets_ms2"][a] / v["g"] * v["counts_per_g"] for a in ("ax", "ay", "az")]
    wave = 1000 * np.sin(2 * np.pi * 25 * np.arange(6000) / 100 + 0.3)
    samples(3, [[round(rest[0]), round(rest[1] + w), round(rest[2])] for w in wave])
    role_temp = {"inlet": 27.0, "outlet": 15.0, "coil": 9.0}
    temps = {f"probe_{CFG['probe_roles'][role]}": value for role, value in role_temp.items()}
    reading = [raw_for(temps[k], k) for k in ("probe_A", "probe_B", "probe_C")]
    tl.write_probes(folder, [(i * 1000 + 400, *reading) for i in range(60)])
    info = {"unit_id": unit, "unit_type": "", "visit_id": "1", "phase": "", "fault_type": "",
            "complete": True, "invalid": False, "fake_data": False, "start_utc": "2027-01-04T01:00:00+00:00", **meta}
    (folder / "metadata.json").write_text(json.dumps(info))
    return folder


class Features(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data, self.out = Path(tmp.name) / "data", Path(tmp.name) / "out"
        self.data.mkdir()

    def run_extract(self, **kw):
        return ex.extract(self.data, self.out, CFG, **kw)

    def test_known_signals(self):
        make_trial(self.data)
        self.run_extract()
        t = pd.read_csv(self.out / "healthy_windows.csv")
        self.assertEqual(list(t.columns), ex.META_COLUMNS + ex.FEATURE_COLUMNS)
        self.assertEqual(len(ex.FEATURE_COLUMNS), 20)
        self.assertEqual(list(t["window_index"]), [0, 1, 2, 3, 4, 5])
        first = t.iloc[0]
        for column, value in {"ambient_temp_mean": 27, "ambient_rh_mean": 60, "inlet_temp_mean": 27,
                              "outlet_temp_mean": 15, "coil_temp_mean": 9, "delta_t_mean": 12, "delta_t_std": 0,
                              "current_slope": 0.02, "airflow_mean": 3.5, "vib_peak_freq": 25.0}.items():
            self.assertAlmostEqual(first[column], value, places=4, msg=column)
        amplitude = 1000 / 8192 * 9.80665
        self.assertAlmostEqual(first["vib_rms"], amplitude / np.sqrt(2), places=2)
        self.assertLess(first["vib_kurtosis"], -1)  # a sine has excess kurtosis -1.5
        self.assertEqual((first["phase"], first["fault_type"]), ("normal", "none"))

    def test_injected_prefix_and_labels(self):
        make_trial(self.data, unit="INJ-1", phase="pre", fault_type="loose_front_panel", pair_id="3")
        make_trial(self.data, unit="INJ-2", phase="")
        make_trial(self.data, unit="INJ-3", unit_type="healthy", phase="pre", fault_type="loose_front_panel")
        rows, skipped, used = self.run_extract()
        self.assertEqual((used, len(rows["injected"]), len(rows["healthy"])), (1, 6, 0))
        self.assertEqual(sorted(s["unit_id"] for s in skipped), ["INJ-2", "INJ-3"])

    def test_skips(self):
        make_trial(self.data, name="trial_1", complete=False)
        make_trial(self.data, name="trial_2", fake_data=True)
        (make_trial(self.data, name="trial_3") / "airflow.csv").unlink()
        short = make_trial(self.data, name="trial_4") / "current.csv"
        short.write_text("\n".join(short.read_text().splitlines()[:-1]))
        make_trial(self.data, unit="INVALID", name="trial_5")  # <data>/INVALID is not read at all
        rows, skipped, used = self.run_extract()
        self.assertEqual(used, 0)
        reasons = {s["trial"]: s["reason"] for s in skipped}
        self.assertEqual(sorted(reasons), ["trial_1", "trial_2", "trial_3", "trial_4"])
        self.assertIn("not complete", reasons["trial_1"])
        self.assertIn("fake", reasons["trial_2"])
        self.assertIn("airflow.csv is missing", reasons["trial_3"])
        self.assertIn("current.csv does not hold", reasons["trial_4"])


if __name__ == "__main__":
    unittest.main()
