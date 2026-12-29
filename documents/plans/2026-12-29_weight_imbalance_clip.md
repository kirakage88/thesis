# Explainer clip 22: vibration and weight imbalance

**Date:** 2026-12-29. **Asked by the researcher:** at least 2.5 minutes, covering vibration analysis, FFT and
spectrum, weight imbalance, ISO guidelines, and what this thesis uses.

## Files

- `codes/animations/vibration_clip.py` (new, class `WeightImbalance`, paced)
- `codes/animations/narration.py` (lines, folder `22 Weight Imbalance`), `render.py`, `animations/README.md`

## Facts it shows

- MPU6500, 100 Hz, ±4 g, about 41 Hz low-pass, 10-s windows; RMS, kurtosis, peak frequency.
- G16 (ANSI/AMCA 204-20; applying it to a split type is our assumption); assumed 0.5 kg fan, r = 47.6 mm,
  1390 rpm: 55 g·mm, 27.5 per end; 2.2 g gives 104.8 g·mm, G61, 2.22 N.
- The first test (2026-12-29, one unit): measured spectra, RMS about 0.2 → 1.3 m/s², labelled as one test.
- Draft values, so re-render after the blower is weighed and measured.

## Done when

The video is 150 s or longer, with voice (en-GB-RyanNeural), silent copy and .srt, and frames show no
overlapping text.

## Revision (same day, asked by the researcher)

- Clip 22: add centripetal force and equivalent weight with a worked example (2.2 N, about 226 g as a hanging
  weight; 105 g mm as 2.2 g at 47.6 mm or 4.2 g at 25 mm); spoken, natural sentences; at least 3 to 3.5 min
  (rendered: 261 s); the FFT part is only a brief mention.
- New clip 23 `vibration_features` (class `VibrationFeatures`, same module): RMS, kurtosis, the Fourier
  transform in more detail, peak frequency; at least 1 min (rendered: 125 s).
