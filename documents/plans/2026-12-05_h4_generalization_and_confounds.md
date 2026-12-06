# Plan: write H4a (generalization) and H4b (confound analysis)

Roadmap item: "Complete the statistical analysis" (Critical, owner John Pacaldo, section 3.1.6).

Checked against `Thesis II Proposal Draft.docx` as saved on 2026-12-05 at 01:44.

## Decisions

1. H4a stays a hypothesis. It tests how much the false positive rate (FPR) rises from healthy units the model trained on to units it has not seen.
2. It passes when the upper end of a 90% bootstrap interval for that rise is 5 percentage points or less.
3. Time since last cleaning is not examined.
4. Only one kit is used, so there is no kit comparison (see `2026-12-05_one_kit_changes.md`).
5. H4b is kept as a descriptive confound analysis with no pass rule. It looks at ambient temperature, relative humidity, time of day and site.
6. Cooling load is not measured; the study says so as a limitation.
7. Residential injected units get extra descriptive reporting under H2a. No new hypothesis is added and the H2a pass rule does not change.

## Who does what

- **Researchers:** apply edits 1–4, 6 and 7 to the SharePoint original. Do not edit the local copy.
- **Claude:** apply edit 5 (`AGENTS.md`) only. Done 2026-12-06.
- Do not create or edit anything in `documents/notes/`. Do not change firmware or code.

"Find" text is quoted from the draft. Equations are written in LaTeX (`$$` for display, `$` for inline); enter them with Word's equation editor. If any "Find" text no longer matches, flag it instead of improvising.

---

## Edit 1: Chapter 1, specific objective for H4a

The current wording speaks of "anomaly score separation", which healthy units cannot show.

**Find:**

> To determine whether anomaly score separation on held-out units remains within 5 percentage points of in-sample performance.

**Replace with:**

> To determine whether the false positive rate on healthy units not seen during model development exceeds the in-sample false positive rate by no more than 5 percentage points.

The research question "Does anomaly score generalize across AC units not seen during model development?" needs no change.

## Edit 2: 3.1.6, new Hypothesis 4A section

**Insert after** the Hypothesis 3 paragraph beginning "Limitations: Mean radiant temperature" and **before** the heading "3.1.7 STANDARDIZE PORTABLE KIT MOUNTING PROTOCOL":

> **Hypothesis 4A**
>
> **Hypothesis:** The false positive rate on healthy units not seen during model development exceeds the in-sample false positive rate by no more than 5 percentage points.
>
> **Trial scores used:** Healthy trial scores from the H2a model with the highest pooled AUC. Injected trials are not used.
>
> **Test:** The held-out false positive rate $\mathrm{FPR}_{\mathrm{out}}$ is the nested leave-one-unit-out FPR defined in Section 3.1.5, in which each unit is judged by a model and a threshold that did not use it. It is taken from the H2a results for this model and is not recomputed; the per-trial flags and unit labels from that run are kept for this analysis. The in-sample false positive rate is obtained by scoring the healthy trials with the final model fitted on all healthy units and comparing them with the threshold $\tau_m$:
>
> $$
> \mathrm{FPR}_{\mathrm{in}} = \frac{\sum_{u \in H} \sum_{t \in u} \mathbf{1}\left[ S_{m,t} > \tau_m \right]}{\sum_{u \in H} n_u}
> $$
>
> The threshold $\tau_m$ is the one defined in Section 3.1.5 from leave-one-unit-out scores. It is not recalculated from the in-sample scores. The generalization gap is
>
> $$
> \Delta \mathrm{FPR} = \mathrm{FPR}_{\mathrm{out}} - \mathrm{FPR}_{\mathrm{in}}
> $$
>
> Its uncertainty is estimated by a bootstrap over units. Healthy units are resampled with replacement, keeping all trials of a unit together, and both rates and $\Delta \mathrm{FPR}$ are recomputed from the same resampled units. This is repeated 2,000 times with a recorded random seed; the models and thresholds are not recomputed. The 5th and 95th percentiles of the resampled gaps form the 90% interval $[L, U]$.
>
> **Decision Rule:** H4a is supported if $U \le 5$ percentage points. It is not supported if $L > 5$ percentage points. Otherwise the result is reported as inconclusive.
>
> **Reporting:** Report $\mathrm{FPR}_{\mathrm{in}}$, $\mathrm{FPR}_{\mathrm{out}}$, $\Delta \mathrm{FPR}$ and its 90% interval, together with the number of flagged trials for each unit under both rates.
>
> **Limitations:** H4a concerns false alarms on healthy units only; it does not show how well faults would be detected on other units. The two rates use thresholds obtained from different sets of units. Because models and thresholds are not recomputed within the bootstrap, the interval may be too narrow. All units come from two sites of one university.

## Edit 3: 3.1.6, H4b section

**Insert directly after** the Hypothesis 4A section:

> **Analysis 4B: Confound Analysis**
>
> This analysis describes whether healthy anomaly scores vary with conditions other than the state of the unit. It has no pass or fail rule.
>
> **Scores used:** Leave-one-unit-out trial scores of healthy units from the H2a model with the highest pooled AUC, summarized as the median score of each visit.
>
> **Ambient conditions:** The Spearman correlation of the visit score with the mean ambient temperature and with the mean relative humidity of the visit is reported, first across all visits and then within units, after subtracting each unit's own average from both variables.
>
> **Time of day:** Each visit is classed from its timestamp as morning (starting before 12:00) or afternoon (starting at 12:00 or later). For units visited in both periods, the difference between the unit's median afternoon and morning visit scores is computed, and the median of these differences is reported with the number of units.
>
> **Site:** The median of the unit-level median scores is reported for each site, together with the difference between sites.
>
> **Uncertainty:** Each correlation, the time-of-day difference and the site difference are given with a 95% bootstrap interval that resamples units, with 2,000 repetitions and a recorded random seed.
>
> **Limitations:** Cooling load is not measured directly. Ambient temperature, relative humidity and time of day are used only as indications of it, so the analysis cannot show that cooling load causes changes in the anomaly scores, or that it has no effect. Ambient temperature and relative humidity are model inputs, so some relationship with the score is expected. The analysis cannot show that a confounder is absent. Site differences cannot be separated from differences between the units at each site. Time since last cleaning is not examined, so its influence on anomaly scores is unknown.

Also change any place that calls H4b a hypothesis.

## Edit 4: 3.1.6, Table 3.10 (trial scores), row "H4a/H4b aggregate"

| Column | Find | Replace with |
|---|---|---|
| Trial aggregation | Median of six, then unit-level summary. | Median of six; H4b then takes a visit summary. |
| Primary use | Leave-one-unit-out and confound checks. | H4a false positive rate gap; H4b confound analysis. |

## Edit 5: `AGENTS.md` (Claude)

In "Current data / analysis design":

**Find:**

> - H4a: leave-one-unit-out within 5 pp of in-sample. H4b: confound checks. H4a and H4b have no full write-up in the draft yet.

**Replace with:**

> - H4a (decided 2026-12; see `documents/plans/2026-12-05_h4_generalization_and_confounds.md`, which overrides the draft here until the draft is updated): ΔFPR = nested leave-one-unit-out FPR − in-sample FPR (final model on all healthy units against the same τ as H2a), highest-AUC H2a model; unit bootstrap, B = 2000, 90% interval; supported if upper end ≤ 5 pp, not supported if lower end > 5 pp, otherwise inconclusive.
> - H4b: confound analysis, descriptive only (no pass rule): healthy visit scores against ambient temperature, RH, time of day (morning/afternoon), and site. Cooling load and time since cleaning are not measured or examined.
> - Residential injected units (H2a, descriptive): compare their ambient temperature and RH with the campus healthy range, report AUC per unit, and label a unit's TPR as not attributable to the fault alone if more than 15% of its pre-injection trials exceed the threshold.

## Edit 6: 3.1.5, new subsection "Visit Times"

**Insert before** the heading "Room Air Speed Measurement":

> **Visit Times**
>
> The times of day of each unit's visits are varied across the monitoring period, so that where possible every unit is recorded both in the morning and in the afternoon. This helps separate differences related to time of day from differences between units.

## Edit 7: 3.1.6, Hypothesis 2A reporting

**Insert after** the sentence ending "median paired difference, direction, and TPR are also reported descriptively." in the H2a "Reporting" paragraph:

> For each residential injected unit, the ambient temperature and relative humidity are compared with the range observed on healthy campus units, and AUC is also reported separately. If more than 15% of a unit's pre-injection trials exceed the threshold, its TPR is reported as not attributable to the fault alone. This label does not change the decision rule.

---

## Done when

- The Chapter 1 objective speaks of the false positive rate.
- The draft has an H4a section with one decision rule based on the ΔFPR interval.
- The H4b section is in the draft with no pass rule, and Table 3.10 matches.
- The "Visit Times" subsection and the H2a residential reporting are in the draft.
- `AGENTS.md` matches edit 5 (done).

## Not covered (decide separately)

- Whether visit schedules allow both morning and afternoon visits for every unit.
- The 12:00 split between morning and afternoon is a proposal.
- Whether 3.1.8 should describe H4a and H4b as validation layers.
