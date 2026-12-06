# Session handoff, 2026-12-06

Read this instead of the session transcript. Authoritative sources are still `AGENTS.md`, the Proposal Draft, and the plans in `documents/plans/`; this file only records what is not already there.

## Workflow changes made this session

- Opencode is removed. Claude plans, writes, and reviews. `AGENTS.md` "Agent workflow" was rewritten to say so.
- Review findings are still reported, not applied silently (user said leave as is).
- Older plans that name Opencode as implementer were left unchanged on purpose (historical).
- `documents/notes/` is still researchers-only. The user may later ask for their notes to be rewritten. Do not edit there even if asked; write the rewrite to `documents/handoff/` or ask the user to change the rule first.

## H4 state

- Plan: `documents/plans/2026-12-05_h4_generalization_and_confounds.md`.
- Edit 5 (`AGENTS.md`) is applied. Edits 1-4, 6, 7 belong to the researchers in the SharePoint draft; not verified whether they are entered.
- Added to Edit 2 ("Test" paragraph): FPR_out is taken from the H2a results for the best model and is not recomputed; per-trial flags and unit labels from H2a are kept.
- No flowchart exists for H4a. The user said none is needed.
- Still open (from the plan): morning/afternoon visit coverage, the 12:00 split, whether 3.1.8 should call H4a/H4b validation layers.

## Clarifications given to the user (not in the plan text)

- FPR_in: one final model fitted on all healthy units, scored on the same healthy trials, against the H2a threshold tau_m (not recomputed).
- FPR_out is the H2a nested leave-one-unit-out FPR for the highest-AUC model at the 95th percentile; reuse it. H4a needs only one new fit (the final model) plus the bootstrap.
- Nested LOUO cost is about 31 + 31 x 30 = 961 fits per model. The H2a code must save per-trial flags and unit IDs.
- The bootstrap resamples the stored per-unit counts (n_u, out_u, in_u) with replacement; nothing is refit, so it runs in milliseconds. This is why the interval may be too narrow (already a stated limitation).
- The reported delta-FPR is the original-data value (all units once). The bootstrap supplies only the 90% interval. The plan implies this but does not say it; the user declined adding a sentence.
- Worked example (made-up numbers): 4 units, n = 60 each, out = 2/8/0/5, in = 1/3/0/2 gives FPR_out 6.25%, FPR_in 2.5%, gap 3.75 pp.
- H4a answers a different question from H2a's FPR: H2a needs FPR <= 15%; H4a needs the gap <= 5 pp, so a model can pass one and fail the other.
