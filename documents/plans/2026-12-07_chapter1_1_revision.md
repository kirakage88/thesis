# Plan: revise Chapter 1.1 for flow and cohesion

Checked against `Thesis II Proposal Draft.docx` as saved on 2026-12-07 at 21:54. Records figures come from `ACU RECORDS.xlsx` (see `documents/handoff/2026-12-06_acu_records_analysis.md`).

This plan **replaces** edits 1 to 6 of `2026-12-06_chapter1_research_gap_rewrite.md`. Edits 7 and 8 of that plan still apply.

## Who does what

- **Researchers:** check the items under "Confirm before editing", then apply the edits to the SharePoint original. Do not edit the local copy.
- Do not create or edit anything in `documents/notes/`. Do not change firmware or code.

## Confirm before editing

1. **Records date.** The records are a Google Sheet that PPO keeps using. Paragraph 4 gives December 6, 2026, the date of the local copy. If a newer copy is downloaded, recompute the figures and change the date.
2. **31 units.** The text says they were selected by purposive sampling. The records list 57 split-type units at the two sites. Check that this matches how the 31 were chosen and what 3.1.3 says.
3. **Literature gap.** The bracketed sentence in paragraph 5 waits for the Chapter II rewrite.

---

## Edit 1: 1.1 (replace the whole section)

**Replace everything** under "1.1 BACKGROUND OF THE STUDY", up to the heading "1.2 OBJECTIVES OF THE STUDY", **with:**

> Air conditioning is essential for maintaining thermal comfort in hot and humid climates such as the Philippines, but it also accounts for a substantial share of building energy consumption. Split-type air conditioning units are widely used because of their efficiency and compact design. Within these systems, the evaporator coil is a critical component; its condition directly affects cooling performance, energy consumption, and overall system lifespan.
>
> Evaporator coils degrade over time due to dust accumulation, corrosion, microbial growth, refrigerant issues, and inadequate maintenance. Niknami et al. (2024) found that fouling covering just 30% of an evaporator's surface area can cause a 13.5% drop in energy efficiency ratio (EER), a 6.4% increase in energy consumption, and a 19.1% reduction in cooling load.
>
> Detecting such problems has measurable value. Koch et al. (2020) examined fault detection and diagnosis (FDD) systems deployed across 550 buildings of 26 organizations and reported a median energy saving of 8%. Deshmukh et al. (2019) showed that faults such as stuck and leaking dampers in academic buildings can be detected from minimal, non-intrusive measurements. These studies concern building HVAC systems rather than individual split-type units. They nevertheless point to predictive maintenance, which uses condition-monitoring data to anticipate when equipment needs attention (Bouabdallaoui et al., 2021), in contrast to preventive maintenance, which services equipment on a fixed schedule.
>
> At Xavier University, the Physical Plant Office (PPO) follows a preventive schedule in which each air conditioning unit is due for cleaning every four months. In practice, from September 2024 to November 2026 the median interval between recorded cleanings was 166 days, and as of December 2026, 82% of cleaned units were past their due date (Physical Plant Office records, accessed December 6, 2026). Repairs are also needed between cleanings: of the 125 repairs recorded in the same period, those with a prior logged cleaning occurred a median of 135 days after it. The records show when units were cleaned and repaired but contain no measurement of how a unit is operating, and 95% of located units are simply listed as "Operational".
>
> Maintenance staff therefore have no recorded evidence of which units are degrading between visits. The records also cannot be used to train a conventional supervised classifier: they list repair work orders for 105 units but hold no sensor measurements from before or during any fault. There is thus no established way, at this university, to tell from non-invasive measurements whether a unit has begun to degrade, or whether such a method works on units it has not seen. [Literature gap sentence to be added after the Chapter II rewrite.]
>
> To address this gap, this study investigates whether unsupervised anomaly detection models (Autoencoder, Isolation Forest, One-Class SVM, and Gaussian Mixture Model), trained only on healthy units and using non-invasive ambient, thermal, current, vibration, and airflow measurements, can detect induced faults and generalize to units not seen during model development. Because labeled operating data do not exist, labeled fault conditions are obtained through controlled fault injection. A single portable sensor kit is rotated through weekly visits across 31 split-type units selected by purposive sampling at the SBM-AVR and the College of Engineering Building. The framework is intended as a triage tool that helps the PPO prioritize inspection, complementing rather than replacing its scheduled preventive maintenance.
>
> The study also examines the Predicted Mean Vote (PMV), a thermal comfort index developed by P.O. Fanger and standardized under ISO 7730 that rates the average thermal sensation of occupants from -3 (cold) to +3 (hot). PMV is calculated from air temperature, radiant temperature, air velocity, relative humidity, metabolic rate, and clothing insulation. Here it replaces the separate ambient temperature and humidity features with a single value, using a separately measured room air speed and assumed values for the remaining inputs, to test whether this composite improves anomaly detection.
>
> The long-term aim is a small, modular sensor kit on every unit, monitoring each one continuously to cover the interval between scheduled visits. This aim is consistent with Xavier University's Campus of the Future and with the wider move toward smart, Industry 4.0/5.0 facilities. The present study is a proof-of-concept toward that aim: it evaluates detection at weekly visits, and leaves continuous deployment and failure forecasting to future work.
>
> This study then aims to answer the following questions:
>
> 1. Which non-invasive sensor measurement groups (ambient, thermal, current, vibration, and airflow) deviate measurably from their healthy baseline when a fault is induced?
> 2. Do vibration features improve anomaly detection over ambient, thermal, and current features alone?
> 3. Which unsupervised model (Autoencoder, Isolation Forest, One-Class SVM, or Gaussian Mixture Model) most reliably detects induced faults?
> 4. Can a PCA-reduced feature set perform no worse than the full 20-feature set?
> 5. Does replacing the raw ambient features with PMV improve anomaly detection?
> 6. Does the false positive rate remain acceptably stable on units not seen during model development?

## Edit 2: move the Normal and Degraded definitions to 1.6

The paragraph beginning "A unit is operationally defined as Normal" is no longer in 1.1. **Add** these entries to "1.6 DEFINITION OF TERMS", in the order that section uses:

> **Normal unit.** A unit that maintains its temperature setpoint, shows no abnormal vibration or electrical behavior during non-invasive technician inspection, and has no documented maintenance concern or unresolved work order in the PPO logs.
>
> **Degraded unit.** A unit with noticeable cooling degradation or restricted airflow, abnormal vibration or electrical behavior found during inspection, or a PPO record of an evaporator fault requiring corrective action.

If 1.6 already defines either term, merge the entries instead of adding a second one.

## Edit 3: 1.3, specific objective 1

**Find:**

> To identify at least one sensor measurement group that demonstrates statistically significant anomaly score separation between a pre-injected unit (normal) and post-injected (induced-fault) condition, using a paired within-unit comparison.

**Replace with:**

> To identify at least one sensor measurement group whose standardized deviation score, measured against the healthy baseline, is significantly higher after fault injection than before it, using a paired within-unit comparison.

---

## Done when

- 1.1 reads in this order: context, coil degradation, value of detection, PPO practice, gap, this study, PMV, long-term aim, questions.
- "This predictive maintenance framework is designed to function" no longer appears.
- The six research questions match the specific objectives in 1.3, and objective 1 uses the new wording.
- No placeholder remains for the access date. The literature gap bracket stays marked until Chapter II is done.
- The table of contents is updated.

## Not covered (decide separately)

- 1.5 still holds the old limitations; apply `2026-12-05_limitations_rewrite.md`.
- 1.4 still lists voltage and set temperature as inputs.
