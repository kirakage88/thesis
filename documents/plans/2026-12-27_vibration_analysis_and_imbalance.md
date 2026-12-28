# Vibration features and blower imbalance weight

**Date:** 2026-12-27 (revised 2026-12-29)
**Status:** Decided 2026-12-28 by the researcher: **blower imbalance replaces loose front panel (F3)**
because the vibration node picks up nothing from the loose panel. Test weight **2.2 g** (actual, changed 2026-12-29 from 2 g) at one end of the
blower. The 3.1.2 vibration and FFT text is in the local draft (2026-12-27); the imbalance text and the
fault renames were written into the **Pacaldo** copy on 2026-12-28 (highlighted). The code label was
renamed on 2026-12-29. The adviser and technician have not agreed yet.

## Still to do before injection

- Pilot: raw vibration, normal against weighted, 2 trials each, same fan speed and mounting. Judge from
  the raw signal (RMS, peak frequency), never from a model score. Record RMS [m/s²] and peak [Hz].
- Measure the fan diameter on each injected unit and confirm the test weight (2.2 g including tape).
- Read ISO 21940-11 itself if the paper is to cite its text. So far only ANSI/AMCA 204-20 was read.
- If any trials were recorded as `loose_front_panel`, they do not count for this fault.

## Values (Carrier 42CVUR016-703, possible INJ-2)

| Item | Value | Source |
|---|---|---|
| Fan speed, High | 1390 rpm (Hi-POWER 1440) | Carrier service manual SVM-12048 |
| Fan diameter, length | 95 × 610 mm (r = 47.6 mm) | parts-seller listing for 43T20325; measure |
| Fan mass | 0.5 kg | **assumed**; not weighed, no published net weight (estimate 0.35–0.7 kg) |
| Balance grade | G16 (BV-1 / BV-2) | ANSI/AMCA 204-20; applying it to a split type is our assumption |

At 1390 rpm: U_per = 55.0 g·mm (27.5 per end, 0.58 g at the rim).

| Test mass, one end | Force | Grade reached |
|---|---|---|
| 0.5 g | 0.50 N | G13.9 |
| 1 g | 1.01 N | G27.7 |
| **2.2 g (chosen)** | **2.22 N** | **G61.0 (3.8 × limit)** |

Equations: ω = 2πN/60; e_per = 1000G/ω; U_per = M·e_per = 9549·G·M/N; per end U_per/2; U = m·r;
G_end = 2·U·ω/(1000·M); F = m·r·ω² (kg, m); f = N/60.

## First test, 2026-12-29 (INJ-2, `calibration/vibration_checks/`, 2.2 g)

| | Normal (5 runs) | 2.2 g (3 runs) |
|---|---|---|
| RMS [m/s²] | 0.19–0.23 | 1.29–1.32 |
| Peak [Hz] | 23.5–24.3 | 24.2–24.3 |

- The mounting tape did not hold the weight; the researcher stopped run `011740` (last window: RMS 0.65).
  The blower will be taken apart and the attachment method changed. Do not run it with tape alone.
- Attach on a surface facing the shaft, removable for recovery. Weigh the blower and measure its diameter
  while it is out. If injection needs a teardown, do the same teardown and refit before the pre trials.
- No `removed` runs yet.
- The peak (24.3 Hz, about 1460 rpm) differs from the 1390 rpm (23.2 Hz) used in the draft; not changed.
- The draft still says the weight is taped over a blade edge and cannot detach: rewrite once the method
  is settled.

## Paper changes (done 2026-12-28, Pacaldo copy only)

Backup: `documents/Thesis II Proposal Draft-Pacaldo (before imbalance edit).docx`.

- 3.1.3, after the pre-injection paragraph: new "Blower Imbalance Fault" text, equations, example, safety.
- `fault_type` label `blower_imbalance`; Table 3.7 row; the F bullet; the H1b example; 3.1.8 Validation
  Layer 1; reference [13] (ANSI/AMCA 204-20).

- 2026-12-29: 2 g changed to 2.2 g (G_end 61.0, F 2.22 N). Backup: `documents/Thesis II Proposal
  Draft-Pacaldo (before 2.2 g edit).docx`.

## Code and repo changes

Done 2026-12-29 (Python and dashboard tests pass, page rebuilt): label `loose_front_panel` →
`blower_imbalance` in: `codes/experiment/features/extract_features.py`
  and `make_synthetic.py`, `codes/experiment/logger/trial_editor.py` (and the logger's fault list),
  `codes/hypothesis/H2/h2.py`, `dashboards/src/logger/SetupDialog.tsx` and `EditTrials.tsx`, and the
  tests that name the old label.

Not done:

- Synthetic windows regenerated 2026-12-29 with `blower_imbalance` as vibration only (`vib_rms` +14 healthy
  SD; lowest post-trial vibration score 4.71). H1, H2, H3, H4 outputs, `results/synthetic/` and the demo
  models still come from the old windows: rerun them. The demo tests fail until H2 `original` is rerun.
- Animation clips and `experiment/fault_*` illustrations.
- Roadmap (Google Doc), `experiment/fault_injection_*`, the experimental procedure guide.
- Record pre, post and recovery for this fault on all three injected units.

The test counts stay the same (15 H1a, 12 H2a).

## Related

`2026-12-07_fault_injection_F1_F3.md` still lists loose front panel; this plan replaces that fault.

## Done when

The pilot shows the weighted blower in the raw signal, the labels are changed everywhere above, and the
Python and page tests pass.
