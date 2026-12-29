# Explainer clips: new scripts, two fault clips, duration tiers

**Date:** 2026-12-29. **Asked by the researcher:** update the script and flow of every clip in the style of the
weight imbalance and vibration features clips; add clips on the other two faults before weight imbalance; follow
these durations: longest above 3 min, long 2.5 to 3, medium 1.5 to 2.5, short 0.5 to 1.5.

## Changes (`codes/animations/`)

- `narration.py`: every line rewritten in spoken sentences; most clips end with a line leading into the next; new
  viewing order in `FOLDERS`.
- `fault_clips.py` (new): `blocked_return`, `reduced_fan`. Effects are worded as expectations, not results; the
  blocked area (about half) is still to be confirmed in the pilot.
- `common.py`: all clips timed to their voice; two-row subtitles; extra lines hold the last picture.
- Stale content replaced: loose front panel → blower imbalance; "tune once or inside every test" → tune once
  (retuning before every fit was dropped, 2026-12-27).
- `intro3d/`: 8 s per line.

## Done when

All clips render with voice, each length falls in a tier, frames show no overlapping text, and both READMEs list
the new order, lengths and tiers.
