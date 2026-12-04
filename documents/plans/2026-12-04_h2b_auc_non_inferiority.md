# Plan: rewrite H2b as an AUC non-inferiority test

Roadmap item: "Resolve the statistics conflicts" (Critical, owner John Pacaldo, section 3.1.6). This closes the H2b part left open in `2026-12-04_statistics_conflicts_h1a_h2a.md`.

Checked against `Thesis II Proposal Draft.docx` as saved on 2026-12-04 at 12:47.

## Decisions

1. H2b is judged on AUC only: AUC(PCA) − AUC(full), non-inferiority margin 0.03.
2. It passes when the lower end of a 90% paired bootstrap interval is above −0.03.
3. McNemar, Spearman, the unit-level ranking claim and the |ΔTPR| ≤ 3 points rule are removed.
4. TPR and FPR of both versions are reported but do not decide the hypothesis.
5. Both injected units are pooled, as in H2a.

## Who does what

- **Researchers:** apply edits 1–3 to the SharePoint original. Do not edit the local copy.
- **Opencode:** apply edit 4 (`AGENTS.md`) only.
- Do not create or edit anything in `documents/notes/`. Do not change firmware or code.

"Find" text is quoted from the draft. Equations are written in LaTeX (`$$` for display, `$` for inline); enter them with Word's equation editor. If any "Find" text no longer matches, flag it instead of improvising.

---

## Edit 1: 1.3 Specific Objectives, H2b bullet

**Find:**

> To determine whether a PCA-reduced feature set is non-inferior to the full 20-feature set for anomaly detection and preserves unit-level anomaly ranking.

**Replace with:**

> To determine whether a PCA-reduced feature set is non-inferior to the full 20-feature set for anomaly detection.

## Edit 2: 3.1.6, Table 3.10 (trial scores), row "H2b PCA score", column "Primary use"

**Find:**

> AUC non-inferiority, unit-level ranking, McNemar diagnostic

**Replace with:**

> AUC non-inferiority

## Edit 3: 3.1.6, Hypothesis 2B (replace the whole section)

**Replace everything from** the heading "Hypothesis 2B UPDATE!!" **through** the paragraph beginning "Decision Rule: H2B is supported if |ΔTPR| ≤ 3 percentage points" (stop before heading 3.1.7), including the ΔTPR, ΔAUC and McNemar equations, **with:**

> **Hypothesis 2B**
>
> **Hypothesis:** A PCA-reduced feature set is non-inferior to the full 20-feature set for anomaly detection.
>
> **Trial scores used:** Two sets of trial scores from the H2a model with the highest pooled AUC: one from the full 20 features and one from the $k$ principal components. Both versions use the same model settings; only the input differs. The number of components $k$ is the smallest number reaching at least 95% cumulative variance when PCA is fitted on all healthy units, and the same $k$ is used in every leave-one-unit-out fit. Both versions are fitted on healthy units only. Injected trials are scored by the final models fitted on all healthy units.
>
> **Test:** The AUC of each version is computed as in Hypothesis 2A, using the pre-injection and post-injection trials of both injected units and all three fault types. The difference is
>
> $$
> \Delta \mathrm{AUC} = \mathrm{AUC}_{\mathrm{PCA}} - \mathrm{AUC}_{\mathrm{full}}
> $$
>
> A negative value means the PCA version separates pre-injection and post-injection trials less well. The non-inferiority margin is 0.03.
>
> The uncertainty of $\Delta \mathrm{AUC}$ is estimated by a paired bootstrap. The matched pre/post trial pairs are grouped by injected unit and fault type. Within each group, pairs are resampled with replacement, keeping the original number of pairs. Both versions are evaluated on the same resampled pairs, and $\Delta \mathrm{AUC}$ is recomputed. This is repeated 2,000 times with a recorded random seed; the models are not refitted. Windows are never resampled. The 5th and 95th percentiles of the resampled differences form the 90% interval $[L, U]$.
>
> **Decision Rule:** H2b is supported if $L > -0.03$. It is not supported if $U < -0.03$. Otherwise the result is reported as inconclusive. The margin is fixed before any injected results are examined.
>
> **Reporting:** Report $k$, the cumulative variance explained, both AUC values, $\Delta \mathrm{AUC}$ and its 90% interval. For each version, also report TPR and measured FPR at the 95th and 85th percentile thresholds, obtained with the procedure in Section 3.1.5 using that version's own scores. These values are descriptive and do not decide the hypothesis. If the PCA version passes on AUC but does not reach a TPR of at least 80% with an FPR of at most 15% at the 95th percentile threshold, this is stated with the result.
>
> **Limitations:** The interval reflects variation among trials from the injected units only, so the result does not show that the PCA version would be non-inferior on other units. Trials recorded in the same session may be correlated, which can make the interval too narrow. Because the model is chosen using the same injected trials, its AUC may be higher than it would be on new data. If both versions separate the faults almost perfectly, the comparison has little ability to distinguish them.

## Edit 4: `AGENTS.md` (Opencode)

In "Current data / analysis design":

**Find:**

> - H2b: PCA (≥ 95% variance) vs. full 20 features: |ΔTPR| ≤ 3 pp and McNemar p > 0.05; Spearman on unit-level medians as support.

**Replace with:**

> - H2b (decided 2026-12; see `documents/plans/2026-12-04_h2b_auc_non_inferiority.md`, which overrides the draft here until the draft is updated): PCA (≥ 95% variance) vs. full 20 features on the highest-AUC H2a model; ΔAUC = AUC_PCA − AUC_full on pre/post trials pooled over both injected units; supported only if the lower end of the 90% paired bootstrap interval (pairs resampled within unit × fault, B = 2000) is above −0.03; not supported if the upper end is below −0.03; otherwise inconclusive. TPR/FPR are descriptive. No McNemar, no Spearman ranking. `documents/draft/h2b_pca_non_inferiority_explained.md` describes an older design.

Under "Open conflicts", remove the "H2b is called non-inferiority" bullet only after the researchers confirm the SharePoint draft is updated.

---

## Done when

- Edits 1–3 are in the SharePoint draft.
- The H2b objective, hypothesis and Table 3.10 row no longer mention unit-level ranking or McNemar.
- The H2b section has one decision rule, based on the ΔAUC interval, and the heading no longer says "UPDATE!!".
- `AGENTS.md` matches edit 4.
- The Spearman mention in 3.1.7 (kit bias check) is unchanged.

## Not covered (decide separately)

- The reason for the 0.03 margin; the adviser may ask for one.
- What H2b does if only one injected unit is available.
- H2b with 18 features if the airflow sensor fails validation.
- How model settings are chosen; they should be fixed before injected results are seen.
