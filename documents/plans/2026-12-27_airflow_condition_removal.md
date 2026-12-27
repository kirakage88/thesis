# Plan: remove the airflow condition from the draft

Date: 2026-12-27.

**Decision (researcher, 2026-12-27):** the condition was written for the DIY sensor, which might not have
worked. A commercial anemometer was bought instead. It works, though it is not very accurate and is a
little noisy, so its features are always used.

The 2026-12-11 validation failed the accuracy and repeatability criteria
(`2026-12-11_airflow_validation_outcome.md`). That is still reported as it is; the criteria are unchanged.

## Edits (`Thesis II Proposal Draft-Pacaldo.docx` only, new text highlighted yellow)

Backup: `documents/Thesis II Proposal Draft-Pacaldo (before airflow condition edit).docx`.

| Place | Change |
|---|---|
| 3.1.6 H3, "Condition:" paragraph | delete |
| 3.1.6 H3, "Trial Scores Used" | delete "If the airflow sensor fails validation, ... giving 18 and 15 features." |
| Airflow validation, purpose paragraph | replace the "conditional" sentences: features are used; results, including unmet criteria, are reported as a limitation; H3 uses a separate room air speed |
| Airflow validation, last sentence | replace "Because the channel is conditional, ... substitute measurement.": unmet criterion is a limitation; features are kept |

## Also

- `2026-12-27_h3_h4_scripts.md`: drop `--no-airflow` and the 18/15 feature case.
- `AGENTS.md`: record the decision.

## Done when

The four places are changed, the file opens, and no other paragraph differs from the backup.
