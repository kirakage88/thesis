# Plan: Draft changes for 20 trials per phase on the injected units (2026-12-20)

**Status:** not yet applied to the draft.

**Decision (researcher, 2026-12-20):** injected units record 20 trials per phase, like healthy visits, instead of 10. Read as 20 per fault and per phase (pre, post, recovery).

**File to change:** `Thesis II Proposal Draft.docx`. Save a copy first as `documents/Thesis II Proposal Draft (before injected 20 trials edit).docx`. Highlight every changed passage in yellow. Re-read each passage before editing, because the draft may have been replaced.

## New numbers

3 units x 3 faults x 3 phases x 20 trials = 540 trials; x 6 windows = 3,240 windows. Per unit: 180 trials, 1,080 windows. Healthy counts do not change.

## Changes

| # | Where | Now | New |
|---|---|---|---|
| 1 | 3.1.3, paragraph on the pre-injection pilot | "exactly 10 valid trials are kept per phase" | "exactly 20 valid trials are kept per fault and phase" |
| 2 | 3.1.5, Table 3.7, Trials per phase | 10; note "30 pooled pairs" | 20; "60 pooled pairs" |
| 3 | Table 3.7, Pre/post pairs per fault | 10 | 20 |
| 4 | Table 3.7, Pre/post pairs per H1A Test | 30 | 60 |
| 5 | 3.1.5, definition of T_p | "(10)" | "(20)" |
| 6 | Equation (5) and (7), any worked numbers | 1,620 windows | 3,240 windows |
| 7 | Data volume table, target row: injection / total windows / total trials | 1,620 / 8,820 / 1,470 | 3,240 / 10,440 / 1,740 |
| 8 | Data volume table, minimum row | 1,620 / 6,420 / 1,070 | 3,240 / 8,040 / 1,340 |
| 9 | Paragraph after that table, per injected unit | 90 trials, 540 windows | 180 trials, 1,080 windows |
| 10 | Same paragraph, scenario totals | 1,470 and 8,820; 1,070 and 6,420 | 1,740 and 10,440; 1,340 and 8,040 |
| 11 | 3.1.6, H1a test | "The 10 paired differences from each of the three injected units are pooled, giving 30" | "20 ... giving 60" |
| 12 | 3.1.6, H1a, reason for pooling | see below | rewrite |
| 13 | 3.1.6, H1b test | "the planned 9 to 10 pairs" | "the planned 20 pairs" |
| 14 | 3.1.6, H2a test | "the 10 pairs from each of the three injected units (30 pairs)" | "the 20 pairs ... (60 pairs)" |
| 15 | 3.1.6, after Table 3.10, the example "a test with 20 pre/post pair uses 20 trial scores, not 120 window scores" | 20, 20, 120 | 60 pairs: 120 trial scores (60 pre, 60 post), not 720 window scores |

Item 15 also corrects the example: a pair has two trials.

## Item 12: the pooling argument no longer holds

The draft justifies pooling by saying a per-unit analysis (45 tests, 10 pairs each) can reject only under perfect separation. With 20 pairs per unit the smallest one-sided p is 1/2^20, far below 0.05/45, so that is no longer true. Proposed replacement for those sentences:

> Pooling gives one result per sensor group and fault type, 15 tests in place of 45, and uses all 60 pairs in each. Because differences are computed within unit, unit-level baselines cancel; pooling assumes only that the direction of the response does not depend on the unit.

The rest of the paragraph (Holm cutoff 0.05/15 = 0.0033, pairing by recording order) stays. The requirement that at least two of the three units show a positive median difference is unchanged.

## Not changed

Hypothesis pass rules, Holm families, bootstrap design, healthy sampling.

## Also affected, outside the draft

- `documents/plans/2026-12-07_experimental_procedure_3_1_10.md` says 10 pre, post and recovery trials. Use 20 if that text is added to the draft.
- Recording time on each injected unit roughly doubles. It has not been measured; confirm with the owners.

## Done when

No passage in the draft gives 10 trials per phase, 30 pooled pairs, or the old totals, and all changes are highlighted.
