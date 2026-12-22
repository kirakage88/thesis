# Plan: healthy-unit sampling (20 units, up to 3 rounds of 20 trials) and three injected units

Date: 2026-12-19. Status: decided by the researchers; the draft text below is written into the local draft with yellow highlights (paper workflow). Supersedes the 31 units / 6 visits / 10 trials wording in the draft.

## Decision

- Healthy units: 20 (31 were identified at inspection). Collection is in rounds; one round is one visit to each of the 20 units, in a randomized order. Each visit is 20 trials of 60 s.
- Target 3 rounds (20 x 3 x 20), minimum 2 rounds (20 x 2 x 20). A single round (20 x 1 x 20) is an emergency floor only; it is not stated in the draft and would be reported as a limitation.
- Fault injection: three residential units (was 1-2, campus or residential). Faults and phases unchanged: 3 faults x pre/post/recovery x 10 trials = 90 trials per unit.
- The pre-injection phase is a pilot on the three units. Pilot trials become pre-injection trials only if the protocol, firmware, mounting, calibration constants and warm-up time were fixed before the first pilot trial and do not change before injection; pre and post are close in time; validity is decided by technical rules only; exactly 10 valid trials per unit per phase.

## Numbers (Equations 4 to 7, Table 3.7 scenarios)

| Scenario | Nh | Ni | V | T | Healthy windows | Injection windows | Total windows | Total trials |
|---|---|---|---|---|---|---|---|---|
| Target | 20 | 3 | 3 | 20 | 7,200 | 1,620 | 8,820 | 1,470 |
| Minimum | 20 | 3 | 2 | 20 | 4,800 | 1,620 | 6,420 | 1,070 |

Per healthy unit: 60 trials / 360 windows (target), 40 / 240 (minimum). Per injected unit: 90 trials / 540 windows. Pooled H1a/H2a pairs: 3 x 10 = 30. Per-unit H1a tests would be 45 (3 units x 15), Holm first cutoff 0.05/45 = 0.00111; the smallest attainable one-sided p with 10 pairs, 1/1024 = 0.00098, is below it and the next, 0.00195, is above it, so the pooling argument is unchanged.

## Draft edits (all highlighted yellow; backup `documents/Thesis II Proposal Draft (before sampling plan edit).docx`)

Chapter 1: abstract-style paragraph (31 units, weekly), the aim paragraph (weekly), scope (31 identified, 20 monitored), limitation on weekly visits (scheduled visits, short collection time).
3.1.1: unit count, "6-month monitoring period" and weekly rotation, 10 trials to 20, residential test units.
3.1.2: "two injected units" in the table descriptions.
3.1.3: target and table 3.4, rotation wording, site count, selection criteria wording, injected-unit section (residential, pilot as pre-injection rule).
3.1.5: Table 3.5 (visit, sampling frame), trials per visit, Tables 3.6 and 3.7, the Nh/V/T/Ni bullets, scenario table, per-unit sentence, TPR sentence, visit times.
3.1.6: pairing, H1a hypothesis, pooled-pairs paragraph (30 pairs, 45 per-unit tests), H1a decision rule, H2a test, H2b/H3 test sentence.
3.1.7: kit-rotation sentence. Training phase sentence (weekly).

## Not changed (flag to the researchers)

- H1a decision rule (decided later the same day): at least two of the three injected units have a positive median difference.
- Fault names changed to blocked return air, reduced fan speed, loose front panel (Table 3.7, F bullet, fault_type labels, H1b example, 3.1.8). H4a limitations now say "All healthy units come from two sites". Backup before this step: `documents/Thesis II Proposal Draft (before fault names edit).docx`.
- Draft 3.1.4 (two kits; assigned to another person, not edited) and the Kit definition (KIT-A/KIT-B): outside this change.
- The equations are Word equation objects; only the surrounding text was edited. Equations (4) to (7) keep their symbols, so they are unchanged.

## Done when

Every unit, visit, trial and pair count in 3.1.1 to 3.1.7 matches the table above; no "31 healthy", "30-40", "1-2 injected", "two injected", "20 pairs" or "weekly" remains in the sampling text; every changed passage is yellow.
