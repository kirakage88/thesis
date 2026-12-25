# Recovery trials: 20 to 10 per fault

**Date:** 2026-12-25
**Status:** logger change (step 1) applied 2026-12-25 at the researcher's request. Draft and `AGENTS.md` not yet changed. Adviser agreement still pending.
**Replaces:** the recovery part of `2026-12-20_injected_trials_20_per_phase.md`. Pre and post stay at 20.

## Why

No hypothesis test uses the recovery trials (H1a and H2a pair pre with post). They stay as a descriptive check that the score falls back once the fault is removed, so the rise is less likely to come from drift (room temperature, time of day, running time). Ten trials (60 windows) are enough for that and save about 1.75 h of recording over three units (90 trials at about 70 s each).

## New counts

| Item | Now | New |
|---|---|---|
| Trials per fault (pre + post + recovery) | 60 | 50 |
| Trials per injected unit | 180 | 150 |
| Windows per injected unit | 1,080 | 900 |
| Injected trials, 3 units | 540 | 450 |
| Injected windows, 3 units | 3,240 | 2,700 |
| Total trials, target / minimum | 1,740 / 1,340 | 1,650 / 1,250 |
| Total windows, target / minimum | 10,440 / 8,040 | 9,900 / 7,500 |

Unchanged: 60 pooled pre/post pairs, 15 H1a tests, 12 H2a tests, all pass rules.

## Changes

### 1. Logger: `codes/experiment/logger/trial_logger.py`

- Beside `TRIALS_PER_PHASE` (line 529), add `TRIALS_PER_RECOVERY = 10`, and change that line's comment to `# pre and post`.
- In `expected_trials()` (line 572), return `TRIALS_PER_RECOVERY` when the phase is `recovery`.
- `renumber_pairs()` needs no change (recovery already has a blank `pair_id`).

### 2. Draft: `Thesis II Proposal Draft.docx` (Section 3.1.5)

Paper workflow: first save `documents/Thesis II Proposal Draft (before 3.1.5 recovery edit).docx`, then edit with yellow highlights.

- Table 3.7, "Trials per phase": "20 pre and post; 10 recovery".
- Equation 5: injected windows = units × faults × (pre + post + recovery trials) × windows = 3 × 3 × (20 + 20 + 10) × 6 = 2,700. Equation 7 (total trials) follows the same form.
- The symbol list under the equations: "trials per injection phase (20)" becomes two entries, pre/post (20 each) and recovery (10). Adjust the sentence that explains Equation (5).
- Scenario table: injection windows 2,700; total windows 9,900 / 7,500; total trials 1,650 / 1,250.
- The paragraph after it: 150 trials and 900 windows per injected unit, plus the new totals.
- Add one sentence where the phases are described: recovery trials are descriptive, used to check that scores return toward the pre-injection level, and enter no hypothesis test.

No change to Validation Layer 1 or the room air speed paragraph: the recovery phase still exists.

### 3. `AGENTS.md`

In the "Three separate residential fault-injection units" bullet: "pre and post 20 trials each, recovery 10", 150 trials per unit, 450 in total, 2,700 windows. In "Open conflicts in the draft", change "3 × 180 = 540 trials, 3,240 windows" to "3 × 150 = 450 trials, 2,700 windows".

## Left alone

- Synthetic data (`make_synthetic.py`, `test_make_synthetic.py`): a test fixture; keeps 20 per phase and 3,240 windows.
- `extract_features.py` and the H1/H2 scripts: none requires a fixed recovery count in what was checked (H1 ignores recovery).
- Trials already in `experiment/data/`: nothing is deleted. `INJ-1` has 20 recovery trials dated 2026-12-22; if they are real study data and not a rehearsal, decide whether to keep all 20 or report the first 10 valid ones.
- `2026-12-07_experimental_procedure_3_1_10.md` already says 10 recovery trials; its pre and post counts are still 10 and should be 20 if that text is used.

## Done when

- The logger shows a target of 10 for a recovery group and 20 for pre, post and healthy.
- The draft's Section 3.1.5 counts match the table above, highlighted.
- `AGENTS.md` matches.
