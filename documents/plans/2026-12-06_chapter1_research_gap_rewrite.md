# Plan: rewrite Chapter 1.1 around the research gap

Roadmap item: "Rewrite 1.1 around the research gap" (Critical, 1.1, 1.2, 1.5). Sits before "Update the questions, objectives, and framework" in Stage 2.

Checked against `Thesis II Proposal Draft.docx` as read on 2026-12-06. Figures come from `ACU RECORDS.xlsx` (see `documents/handoff/2026-12-06_acu_records_analysis.md`). The old `#ACU MASTERLIST 2024NOV26.xlsx` double-counts its units and is superseded.

**Update 2026-12-07:** edits 1 to 6 are replaced by `2026-12-07_chapter1_1_revision.md`. Only edits 7 and 8 of this plan still apply.

## Decision

The gap is stated in 1.1 from three facts: units are cleaned less often than scheduled and are not examined in between, PPO records hold no operating measurements, and labeled operating data do not exist. The study is a proof-of-concept toward continuous per-unit monitoring (Campus of the Future); it tests detection at weekly visits and does not claim continuous monitoring or failure forecasting.

## Who does what

- **Researchers:** apply the edits to the SharePoint original. Do not edit the local copy.
- Do not create or edit anything in `documents/notes/`. Do not change firmware or code.
- "Find" text is quoted from the draft. If any "Find" text no longer matches, flag it instead of improvising.

## Confirm before editing

1. **PPO records.** The records are PPO's own, shared with the researchers (confirmed 2026-12-07). Cite the file, owner, and date shared in the proposal.
2. **31 units.** The draft says 31 units were identified at the two sites. The records list 67 units there, 57 of them split-type. State that 31 is the selected subset, or correct the number.
3. **Literature gap.** The bracketed sentence in Edit 2 waits for the Chapter II rewrite. Do not fill it with a claim about prior work that Chapter II does not support.

---

## Edit 1: 1.1, replace the "need for between-visit monitoring" paragraph

**Find (whole paragraph):**

> The need for continuous, between-visit monitoring is supported by historical PPO maintenance logs

**Replace with:**

> The Physical Plant Office (PPO) schedules each air conditioning unit for cleaning every four months; its cleaning log assigns each unit a due date about 120 days after the last cleaning. In practice, from September 2024 to November 2026 the median interval between recorded cleanings was 166 days, and as of December 2026, 82% of cleaned units were past their due date. Faults arise between these visits: of the 125 repairs recorded in the same period, those with a prior logged cleaning occurred a median of 135 days after it, and 58% involved refrigerant leaks or piping. PPO's records, kept in a spreadsheet of inventory, cleaning and repair logs, document when units were cleaned and repaired, but contain no measurement of how a unit is operating. Unit status is a coarse label (95% of units are listed as "Operational"). Maintenance staff therefore cannot tell which units are degrading between visits without physical disassembly of the evaporator. This is the information gap that this study addresses.

This replaces the 13-MAR-23 example. Keep it as a one-clause example only if the adviser wants a named case.

## Edit 2: 1.1, replace the "information gap" paragraph

**Find (whole paragraph):**

> Scheduled preventive maintenance ensures regular cleaning every 3-4 months, but the interval between services creates an information gap

**Replace with these three paragraphs:**

> The same records show why a conventional supervised classifier cannot fill this gap. PPO holds repair work orders for 105 units, but no sensor measurements of any unit, before or during a fault, so there are no labeled operating data to learn from. This study therefore uses unsupervised anomaly detection, which learns the operating pattern of healthy units and flags deviations from it, and obtains labeled fault conditions through controlled fault injection.

> Units are examined only at infrequent and often delayed visits, PPO's records contain no operating-condition measurements, and labeled operating data do not exist. There is therefore no established way, at this university, to tell from non-invasive measurements whether a unit has begun to degrade, or whether such a method works on units it has not seen. [Literature gap sentence to be added after the Chapter II rewrite.]

> To address this gap, this study investigates whether unsupervised models (Autoencoder, Isolation Forest, One-Class SVM, and Gaussian Mixture Model), trained on healthy units and using only non-invasive ambient, thermal, current, vibration, and airflow measurements, can detect induced evaporator faults and generalize to units not seen during model development. A single portable kit is rotated across the 31 split-type units sampled at the SBM-AVR and the College of Engineering Building, so the study evaluates the detection method at weekly visits. It does not itself test continuous deployment or forecast failure. The framework is intended as a complementary triage tool alongside, not a replacement for, the scheduled preventive maintenance of the PPO.

## Edit 3: 1.1, fold in the triage-tool paragraph

**Delete** the paragraph starting "This predictive maintenance framework is designed to function as a complementary triage tool". Its content is now in the last paragraph of Edit 2.

## Edit 4: 1.1, closing paragraph before the research questions

**Insert, immediately before** "This study then aims to answer the following questions:"

> The long-term aim is a small, modular sensor kit on every unit, so that all units are monitored continuously and in real time, replacing the manual cycle of scheduled visits and records and covering the interval between visits. This aim is consistent with Xavier University's Campus of the Future, and with a wider move toward smart, Industry 4.0/5.0-type facilities and the inclusion of AI and machine learning in engineering education. The present study is a proof-of-concept toward that aim. Continuous deployment and failure forecasting are left for future work.

## Edit 5: 1.1, final paragraph order and small fixes

1. Air conditioning is essential… (unchanged)
2. Evaporator coils degrade… (unchanged)
3. Edit 1 (maintenance gap)
4. Broader research supports the value… Koch and Deshmukh (unchanged; fix "stuck0damper" and "monthy")
5. Edit 2, first paragraph (data gap)
6. Edit 2, second paragraph (research gap)
7. Edit 2, third paragraph (study approach)
8. Predicted Mean Vote… (unchanged; "evaporation degradation" becomes "evaporator degradation")
9. A unit is operationally defined as Normal… (unchanged)
10. Edit 4 (long-term aim)
11. "This study then aims to answer the following questions:" and the four questions.

## Edit 6: 1.1, research question 1

**Find:**

> (ambient, current and power signatures, vibration spectral features, and airflow)

**Replace with:**

> (ambient, thermal, current, vibration spectral features, and airflow)

## Edit 7: 1.2, main objective

**Replace the whole paragraph** starting "The main objective of this study is to design and develop a predictive maintenance model" **with:**

> The main objective of this study is to develop and evaluate an unsupervised anomaly detection framework for coiled evaporators in split-type air conditioning units, using non-invasive ambient, thermal, current, vibration, and airflow measurements. The study tests whether such a framework can detect induced faults and generalize to units not seen during model development, as a proof-of-concept triage tool that could help address the information gap between scheduled preventive maintenance visits at Xavier University.

## Edit 8: 1.3, specific objectives 5 and 6

Objective 1 is reworded in edit 3 of `2026-12-07_chapter1_1_revision.md`.

**Find:**

> To determine whether replacing raw environmental sensor features with a single PMV metric changes anomaly detection sensitivity relative to raw environmental features alone.

**Replace with:**

> To determine whether replacing raw environmental sensor features with a single PMV metric improves anomaly detection, measured by the difference in AUC relative to the raw environmental features.

**Find:**

> To determine whether anomaly score separation on held-out units remains within 5 percentage points of in-sample performance.

**Replace with:**

> To determine whether the false positive rate on held-out units stays within 5 percentage points of the in-sample rate.

## Edits 9 and 10: moved

The 1.5 class-imbalance and monitoring-frequency changes are now part of `2026-12-05_limitations_rewrite.md`, which replaces the whole of 1.5. Make no 1.5 edits from this plan.

---

## Other sections affected

| Section                  | Change                                                                                 | Roadmap item                                                                                    |
| ------------------------ | -------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| 1.4 conceptual framework | Still lists voltage and set temperature as inputs                                      | "Update the questions, objectives, and framework"                                               |
| Chapter II               | Add the literature gap and comparison table; supplies the bracketed sentence in Edit 2 | "Add the comparison table and research gaps"                                                    |
| 3.1 and 3.1.3            | The "13 known-fault units" claim and "30 to 40 units" wording                          | "Remove the claim that known-fault units will validate the system"                              |
| 3.1.6                    | H4a and H4b sections are missing; Objective 6 depends on them                          | "Apply the decisions from Stage 1 and write the procedures and pass rules for H3, H4a, and H4b" |
| 3.1.1                    | Check the research design overview for the old "close the gap" wording (not yet read)  | none; add if found                                                                              |
| Chapter IV               | The discussion should return to the gap and say what the results show about it         | none yet                                                                                        |

## Done when

- 1.1 states the gap, its evidence, and the study's scope, with no "2,599", "13 known-fault", or "0 to 3" figures.
- The main objective and objectives 5 and 6 match Hypotheses 3 and H4a.
- Every figure cites the PPO records file and date.
- The literature gap sentence is filled in from Chapter II, or the bracket is still marked.
- The table of contents is updated.

## Not covered (decide separately)

- Whether to name the 13-MAR-23 repair as an example in 1.1.
- Whether the "Descriptive analysis of units over repeated visits" (per-unit trend across 5–6 visits) becomes a stated analysis; it is not in the hypotheses now.
- The Significance of the Study section, if the adviser wants one for the Industry 4.0/5.0 and education argument.
