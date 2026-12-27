# Rename "leave-one-unit-out" to "20-fold unit cross-validation" (2026-12-27)

Decided by the researcher on 2026-12-27 (first as "k-fold cross-validation", then as "20-fold unit
cross-validation"). Name only: the method does not change. Each fold is one whole healthy unit, false
alarms use the nested version, and injected units are never fitted. The name assumes 20 healthy units.

## Changes (local draft, highlighted yellow)

- Section 3.1: every "leave-one-unit-out" wording now says "20-fold unit cross-validation"; the last
  fit sentence in H2B says "cross-validation fit".
- Section 3.2.2: first sentence of the holdout text rewritten; the "80-20 split ... 5-folds" paragraph
  replaced by four paragraphs on the 20 folds, the threshold, the nested false positive rate and the
  injected units.
- Backups in `documents/`: "before k-fold naming edit" and "before 3.2.2 20-fold edit".

## Roadmap (Clean Roadmap tab, highlighted yellow)

One new step before "Rewrite model development"; the name replaced in two existing steps.

## Not in this change

The Fig 3.3 sample table (accuracy), the tuning text in 3.3 and the statistics text in 3.4. Scripts and
the `leave_one_unit_out` clip keep their names.
