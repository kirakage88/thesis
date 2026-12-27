# Vibration features and blower imbalance weight

**Date:** 2026-12-27
**Status:** 3.1.2 vibration and FFT text written into the local draft on 2026-12-27 (highlighted). The imbalance part is not applied. **Apply only when (1) the researchers decide to use blower imbalance
and (2) the imbalance test is finished.** Until then the three faults stay as they are.
**Proposed role:** replaces loose front panel (F3) if that fault shows no vibration change. Not a fourth
fault. Needs adviser and technician agreement.

## Before applying

- Test result: raw vibration, normal against taped, 2 trials each, same fan speed and mounting.
  Judge from the raw signal (RMS, peak frequency), never from a model score.
- Fill in: weight used [g], radius [mm], blower mass [kg], fan speed [rpm], tape position, RMS normal and
  taped [m/s²], peak frequency [Hz].
- Check the balance grade and formula in a copy of ISO 21940-11 before citing it.

## Paper changes (local draft, highlighted yellow)

Save `documents/Thesis II Proposal Draft (before vibration edit).docx` first, and re-read the draft.

### 3.1.2, vibration features

This part does not depend on imbalance and can be done at any time (existing roadmap step). It must match
`codes/experiment/features/extract_features.py`:

- MPU6500, ±4 g, low-pass about 41 Hz, sampled at 100 Hz (50 Hz limit), 10-s windows.
- The mean of each axis is removed in each window.
- RMS = square root of the sum of the three axis variances.
- Kurtosis = excess kurtosis of the axis with the largest variance.
- Peak frequency = largest peak of the summed power spectrum of the three axes, excluding 0 Hz
  (0.1 Hz resolution).

### 3.1.10, test weight

State the weight, tape position, how it is secured, and why that amount:

1. ISO 21940-11 balance grade G [6.3] gives the permissible offset e = G / ω, with ω = 2π·rpm / 60.
2. Permissible unbalance U = rotor mass × e, for the whole rotor.
3. Equivalent mass at the tape radius m = U / r.

Worked example with assumed values (0.5 kg, 50 mm, 1,200 rpm): e ≈ 0.050 mm, U ≈ 25 g·mm,
m ≈ 0.5 g. A long blower is balanced in two planes, so the allowance at one end is about half of this.
Tape at one end is then about twice the limit at 0.5 g and eight times at 2 g. Replace the example with
the measured values. Say that the standard is used only to size the test weight, not to grade the unit,
and that it assumes a rigid rotor.

Safety: unit off at the breaker, technician opens it, tape wrapped over the blade edge, 2 g maximum,
removed and checked after the post trials.

## If imbalance replaces loose front panel

- Draft: Table 3.7, the F bullet, the `fault_type` list, and any H1b or 3.1.8 text naming the fault.
- New label `blower_imbalance` in: `codes/experiment/features/extract_features.py` and
  `make_synthetic.py`, `codes/experiment/logger/trial_editor.py`,
  `codes/hypothesis/H2/h2.py`, `dashboards/src/logger/SetupDialog.tsx` and `EditTrials.tsx`,
  and the tests that name the old label.
- `AGENTS.md`, `documents/plans/2026-12-07_fault_injection_F1_F3.md`, the roadmap.
- Record pre, post and recovery for this fault on all three injected units.

The test counts stay the same (15 H1a, 12 H2a).

## Done when

The weight and its reason are in 3.1.10 with measured values, the feature formulas are in 3.1.2, and, if
the fault was replaced, the label is changed everywhere above and the Python and page tests pass.
