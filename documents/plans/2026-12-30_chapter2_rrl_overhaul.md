# Plan: Chapter 2 (RRL) overhaul

Date: 2026-12-30. Status: proposed structure, waiting for the researchers' approval. No draft text changed.

## Basis

Current Chapter 2 (Pacaldo copy): one subsection per study ([1] to [10]) plus "Additional RRL Unsupervised", about 22 pages by the table of contents (pp. 23 to 45). Mostly supervised methods, no synthesis, no research gap section.

Structures actually read on 2026-12-30:

| Source | Literature part | Method explanations | Takeaway |
|---|---|---|---|
| Lemke, bachelor thesis, Würzburg / DLR, 2023 ([PDF](https://elib.dlr.de/196718/1/Bachelorthesis_Lemke.pdf)) | "State of the Art" inside Ch 1: concept, related work, then why unsupervised | Ch 2 Theory and Ch 3 Methodology, only methods used | Each study: what it did, then its limit for this case |
| Erdmann, master's thesis, LMU Munich, 2018 ([PDF](https://epub.ub.uni-muenchen.de/60291/1/Erdmann_Unsupervised_Anomaly_Detection_Sensor_Data.pdf)) | Ch 2, grouped by type of approach, opens with surveys and selection criteria | Ch 4 to 6, only methods used or compared | Group by topic, explain the grouping |
| Chevtchenko et al., conference paper, 2023 ([arXiv](https://arxiv.org/pdf/2310.14949)) | "Related Works", short | Short model paragraphs in Methodology | Contrast related work with "our work" |

Limits: a small sample, none Philippine. DiVA, several other repositories, one Offenburg thesis and one PMC article could not be read. The structure below is a recommendation, not a verified school format. Confirm the format with the adviser.

## Proposed structure

CHAPTER II: REVIEW OF RELATED LITERATURE

Opening paragraph: scope, how studies were found, how the chapter is grouped.

| Section | Content | Old studies to reuse |
|---|---|---|
| 2.1 Split-type indoor units and their faults | Coil, blower, filter and airflow faults, effect on cooling and energy, maintenance practice, local context | none, new |
| 2.2 Predictive maintenance in HVAC | Reactive, preventive, predictive; condition-based monitoring | [1], [6], condensed |
| 2.3 Condition monitoring sensors | Coil, inlet and outlet temperature and delta T, humidity, current, vibration, airflow; low-cost IoT; non-invasive mounting | parts of [5] |
| 2.4 Supervised fault detection and its limits | One condensed section: what was achieved, and why labeled fault data is the barrier | [2], [3], [4], [7], [9] |
| 2.5 Unsupervised anomaly detection | 2.5.1 Isolation Forest, 2.5.2 One-Class SVM, 2.5.3 Gaussian Mixture Model, 2.5.4 Autoencoder. Studies that used each, not how each works | [5], merged with the "Additional RRL" text |
| 2.6 Thermal comfort (PMV) as a model input | PMV (ISO 7730) and studies using comfort indices as features (H3) | none, new |
| 2.7 Evaluating models without natural failures | Fault injection, false alarms on healthy units, splitting by unit (H1, H2, H4) | none, new |
| 2.8 Synthesis and research gap | Comparison table, then the gap and how this study addresses it | none, new |

Comparison table columns: study, equipment, sensors, model, needs labeled faults, how validated, limitation.

Drop: [8] (magnetic sensors) and [10] (supervised algorithm summary), unless a sentence of theirs is still needed.

## How to write each study

Two to five sentences: what was studied, data and method, main result, limitation, relation to this study. Group several similar studies in one paragraph. No algorithm tutorials (those go to Chapter 3).

Size (set by the researcher, 2026-12-30): 10 to 15 studies. A school or adviser minimum would override this. Suggested pages: about 7 to 10, mostly from the last five years.

| Section | Studies |
|---|---|
| 2.1 Units and coil problems | 1 to 2 |
| 2.2 Predictive maintenance | 1 to 2 |
| 2.3 Sensors | 2 |
| 2.4 Supervised fault detection | 1 to 2 |
| 2.5 Unsupervised anomaly detection | 3 to 5 |
| 2.6 PMV | 1 |
| 2.7 Evaluating without failures | 1 |

That is 10 to 15, including 2 to 3 local studies if relevant ones exist. The original method papers for the four models and ISO 7730 are cited in Chapter 3 and are not counted (proposed). Since [1] to [7] and [9] cannot all fit with the new studies, keep only the strongest.

## Gap statement

Write it only after the search. Working idea to test: unsupervised detection on split-type units, with low-cost non-invasive sensors, trained on healthy units only and tested on units it never saw. Do not claim "no study exists"; say what was searched and what was not found.

## Steps

1. Researchers approve the structure and confirm the format with the adviser.
2. Search per section (web search, Google Scholar by the researchers, university library). Keep a source table: citation, link, DOI, section, full text read (yes or no).
3. Open every study before citing it. Check authors, year, venue and DOI against the publisher. Known problems: the [5] reference entry is wrong. Correct (checked by web search 2026-12-30): Bouabdallaoui, Y., Lafhaj, Z., Yim, P., Ducoulombier, L., & Bennadji, B. (2021). Predictive Maintenance in Building Facilities: A Machine Learning-Based Approach. Sensors, 21(4), 1044. https://doi.org/10.3390/s21041044. Years differ for [6] and [9].
4. Save `documents/Thesis II Proposal Draft (before Chapter 2 edit).docx` from the Pacaldo copy.
5. Write the new chapter into `Thesis II Proposal Draft-Pacaldo.docx` only, with yellow highlights. Do not edit the -Asio or -Sulibio copies.
6. Renumber references in order of first citation. Keep [13] (cited in Chapter 3). Check whether [11] and [12] are cited anywhere before keeping or removing them.
7. Update the table of contents. Researchers finalize in SharePoint.

## Suggested roadmap steps (not yet added)

- [ ] Approve the Chapter 2 structure and confirm format with adviser
- [ ] Collect and verify studies per section, including local ones
- [ ] Write Chapter 2 with comparison table and research gap
- [ ] Replace supervised model explanations in 3.3 with the four unsupervised models

## Related, separate task

Chapter 3 section 3.3: replace kNN, decision tree, random forest, XGBoost and CNN with Isolation Forest, One-Class SVM, GMM and Autoencoder. Keep shortened neural network basics. Also outdated: Friedman test, Streamlit dashboard. Needs its own plan. Leave 3.1.4 alone (assigned to another person).

## Done when

Every section above is written and highlighted, every cited study was opened and its reference checked, the comparison table and gap are in, reference numbers match, and no supervised tutorial remains in Chapter 2.
