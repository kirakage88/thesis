# Plan: resolve the statistics conflicts (H1a, H2a, threshold, FPR)

Roadmap item: "Resolve the statistics conflicts" (Critical, owner John Pacaldo, section 3.1.6).

Checked against `Thesis II Proposal Draft.docx` as saved on 2026-12-04.

## Decisions

1. H1a and H2a pool the two injected units. H1b keeps the units separate.

2. The H2a false positive rate (FPR) limit is 15%.

3. Healthy units are scored by nested leave-one-unit-out.

4. The threshold is the 95th percentile. H2a passes on a measured FPR of 15% or less. The 85th percentile result is reported only.

5. H2b will be rewritten separately. Do not edit it here.

6. H2a TPR is pooled over both injected units and all three fault types.

7. For the H2a Wilcoxon requirement, one fault type with a Holm-adjusted p-value below 0.05 is enough for a model.

## Who does what

- **Researchers:** apply edits 1–17 to the SharePoint original, in order. Do not edit the local copy.
- **Opencode:** apply edit 18 (`AGENTS.md`) only.
- Do not create or edit anything in `documents/notes/`. Do not change firmware or code.

Section numbers follow the body headings (the table of contents numbers differ). "Find" text is quoted from the draft. Equations are written in LaTeX (`$$` for display, `$` for inline); enter them with Word's equation editor. If any "Find" text no longer matches, flag it instead of improvising.

---

## Chapter I

### Edit 1: 1.3 Specific Objectives, first H2a bullet

**Find:**

> verify that it achieves a true positive rate (TPR) of at least 80% on injected faults at a fixed false positive rate: 5%; and

**Replace with:**

> verify that it achieves a true positive rate (TPR) of at least 80% on injected faults while keeping the false positive rate (FPR) on healthy units at or below 15%; and

### Edit 2: 1.3, second H2a bullet

**Find:** > TPR at the fixed FPR

**Replace with:** > TPR at the primary threshold

## 3.1.2 Sources of Data

### Edit 3: `healthy_windows.csv` paragraph (replace the whole paragraph)

**Starts:** > "healthy_windows.csv" is the reference set.

**Replace with:**

> "healthy_windows.csv" is the reference set. It contains only windows from healthy units under normal conditions. So that the models are evaluated on units they have not seen, healthy units are scored by leave-one-unit-out: one unit is excluded, the standardization scaler and the model (and the PCA transformation for the PCA variant) are fitted on the remaining units, and the excluded unit is scored. This is repeated until every healthy unit has been excluded once. These scores set the anomaly threshold. The false positive rate is estimated by a second, nested level of leave-one-unit-out (Section 3.1.5). A final model fitted on all healthy units scores the injected units. Partitions are always formed by unit, not by window.

### Edit 4: `injected_windows.csv` paragraph

**Find:**

> These windows are transformed with the healthy-fitted parameters and scored by the trained models, but they never contribute to fitting. Each injected unit is analyzed separately.

**Replace with:**

> These windows are transformed with the parameters fitted on all healthy units and scored by the final models, but they never contribute to fitting or to setting the threshold. H1a and H2a pool the trials from the two injected units; H1b analyzes each injected unit separately.

## 3.1.5 Data Gathering Procedure

### Edit 5: Table 3.5, definitions

| Term            | Current                                                               | New                                                                                                                                 |
| --------------- | --------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Training window | A window from a healthy unit used to fit the scaler, PCA, and models. | A window from a healthy unit included in a particular fit of the scaler, PCA, or model.                                             |
| Scoring window  | A window from an injected or held-out unit used only for evaluation.  | A window scored by a fit that did not use its unit. Healthy units take turns as scoring units; injected units are only ever scored. |

### Edit 6: Table 3.7, design parameters

Change the row label "H1a tests per injected unit" to "H1a tests (injected units pooled)". The value stays 15 (5 sensor groups × 3 faults).

### Edit 7: scaler sentences

**Find:**

> The scaler is fitted on healthy training windows only and applied unchanged to all other windows. For the PCA variant, the same healthy training windows are used:

**Replace with:**

> In each fit, the scaler uses only the healthy training windows of that fit and is applied unchanged to the windows being scored. For the PCA variant, the same training windows are used:

### Edit 8: threshold, TPR and FPR

**Replace everything from** "The anomaly threshold is set from held-out healthy trials, not from the training windows:" **through** the equation under "TPR and FPR are:" (stop before "Table 3.9 summarizes…") **with:**

> The anomaly threshold is set from healthy trials scored by models that did not train on them. Let $H$ be the set of healthy campus units. For each unit $u \in H$, model $m$ is fitted on all units in $H$ except $u$ and then scores the trials of $u$. The threshold is the 95th percentile of these scores, pooled over all units:
> 
> $$
> \tau_m = Q_{0.95}\left\{ S_{m,t}^{(-u)} : t \in u,\; u \in H \right\}
> $$
> 
> where $S_{m,t}^{(-u)}$ is the score of trial $t$ from the model fitted without unit $u$. A final model is then fitted on all units in $H$. A trial from an injected unit is flagged when its score from the final model, $S_{m,t}$, exceeds $\tau_m$.
> 
> Because about 5% of the scores used to set $\tau_m$ lie above it by construction, the same comparison cannot measure the false positive rate. The FPR is therefore estimated by nested leave-one-unit-out. For each healthy unit $u$, a separate threshold $\tau_m^{(-u)}$ is obtained by repeating the procedure above using only the other units. Each unit $v \neq u$ is scored by a model fitted without both $u$ and $v$, giving scores $S_{m,t}^{(-u,-v)}$:
> 
> $$
> \tau_m^{(-u)} = Q_{0.95}\left\{ S_{m,t}^{(-u,-v)} : t \in v,\; v \in H,\; v \neq u \right\}
> $$
> 
> Unit $u$ is then scored by the model fitted without $u$ and compared with $\tau_m^{(-u)}$, so it contributes to neither the model nor the threshold used to judge it:
> 
> $$
> \mathrm{FPR}_m = \frac{\sum_{u \in H} \sum_{t \in u} \mathbf{1}\left[ S_{m,t}^{(-u)} > \tau_m^{(-u)} \right]}{\sum_{u \in H} n_u}
> $$
> 
> The true positive rate is computed from the post-injection trials of both injected units and all three fault types:
> 
> $$
> \mathrm{TPR}_m = \frac{1}{N_{\mathrm{post}}} \sum_{t=1}^{N_{\mathrm{post}}} \mathbf{1}\left[ S_{m,t} > \tau_m \right]
> $$
> 
> where $n_u$ is the number of trials of healthy unit $u$, $N_{\mathrm{post}}$ is the number of post-injection trials, and $\mathbf{1}[\cdot]$ equals 1 when the condition is true and 0 otherwise. The thresholds $\tau_m^{(-u)}$ are used only to estimate the FPR. The 85th percentile threshold, with its TPR and nested FPR, is computed the same way and reported as additional information. Thresholds are set from healthy campus units only. A residential injected unit may score above the threshold even when healthy, so the proportion of its pre-injection trials above the threshold is reported alongside the TPR.

### Edit 9: Table 3.9, data objects

| Object          | Contents: new                                               | Use: new                     |
| --------------- | ----------------------------------------------------------- | ---------------------------- |
| Training matrix | Healthy windows of the units included in the fit.           | Fit scaler, PCA, and models. |
| Scoring matrix  | Windows of the excluded healthy units, or injected windows. | Score only; no fitting.      |

## 3.1.6 Statistical Analysis

### Edit 10: workflow step "Fit the healthy baseline" (replace the step)

> **Fit the healthy baseline.** For the H1 family, compute the mean and standard deviation of each feature from all healthy units. For the H2 family, fit the scaler, PCA, and models on healthy units only, using the leave-one-unit-out scheme in Section 3.1.5 for healthy scores and a final fit on all healthy units for injected scores. Injected units are never used for fitting.

### Edit 11: workflow steps "Aggregate to the trial" and "Pair the trials" (replace both)

> **Aggregate to the trial.** Take the median of the six window scores. This produces one trial score per group or per model.
> 
> **Pair the trials.** Match pre-injection trial k with post-injection trial k from the same unit and fault type. The pairing is fixed before analysis. H1a and H2a then pool the pairs from the two injected units; H1b analyzes each unit separately.

### Edit 12: threshold paragraph after Table 3.10 (replace the whole paragraph)

**Starts:** > The threshold is set on held-out healthy trials and applied unchanged to injected trials.

**Replace with:**

> The threshold is set at the 95th percentile of leave-one-unit-out scores from healthy units and applied unchanged to injected trials. TPR is the proportion of post-injection trials above the threshold. FPR is the proportion of healthy trials flagged under nested leave-one-unit-out. Results at the 85th percentile are reported as additional information.

Hypothesis 1A needs no change; it already pools the units.

## Hypothesis 2A

### Edit 13: test and equations

**Replace** the whole "Test:" paragraph **and the three equations under it** (τα, TPR, FPR) **with:**

> **Test:** For each model × fault, use a paired one-sided Wilcoxon signed-rank test on the pre/post model trial scores, pooling the 10 pairs from each of the two injected units (20 pairs). Holm correction is applied across the 12 model × fault tests. TPR is the proportion of post-injection trials above the threshold, pooled across both injected units and all three fault types. The threshold $\tau_m$, TPR, and FPR are computed as defined in Section 3.1.5. The proportion of pre-injection trials above $\tau_m$ is also reported for each injected unit. It shows whether the unit already appeared unusual before the fault was introduced, and it does not count toward the FPR criterion.

Keep all AUC equations. AUC is computed on the pooled pre- and post-injection trials of both units.

### Edit 14: decision rule (replace the paragraph)

> **Decision Rule:** H2a is supported if at least one model has a Holm-adjusted pre/post p-value below 0.05 for at least one fault type and, with its threshold set at the 95th percentile, achieves a pooled TPR ≥ 80% on injected faults and a measured nested leave-one-unit-out FPR ≤ 15%. The 95th percentile aims for an FPR near 5%; 15% is the largest measured FPR accepted. Results at the 85th percentile are reported but do not decide the hypothesis. If the AUC winner is not the model that passes this rule, both results are reported.

### Edit 15: reporting

**Find:** > TPR at 5% and 15% FPR, FPR,

**Replace with:** > TPR and measured FPR at the 95th and 85th percentile thresholds, the proportion of pre-injection trials flagged,

**Then add at the end of the Reporting paragraph:**

> Each injected unit's median paired difference, direction, and TPR are also reported descriptively.

## 3.1.8 Validity and Reliability Measures

### Edit 16: Validation Layer 1, last sentence

**Find:**

> the model achieves a True Positive Rate (TPR) of ≥80% in flagging the injected faults (H2a).

**Replace with:**

> the model achieves a True Positive Rate (TPR) of ≥80% in flagging the injected faults while keeping the false positive rate on healthy units at or below 15% (H2a).

## 3.2.2 Data Splitting

### Edit 17: replace the whole section, including Figures 3.1–3.3 and their tables

> **3.2.2 Data Splitting**
> Data are split by air conditioning unit, never by window or trial, because windows and trials from the same unit are correlated. Healthy units are evaluated by leave-one-unit-out: each unit is excluded in turn, the scaler and models are fitted on the remaining units, and the excluded unit is scored. A nested level of the same procedure estimates the false positive rate (Section 3.1.5). Final models are fitted on all healthy units. The injected units are held out entirely and are used only for testing.

Afterwards, update the table of contents, list of figures and figure numbers.

## Project notes

### Edit 18: `AGENTS.md` (Opencode)

In "Current data / analysis design":

- In the H2a bullet, replace the threshold wording with: threshold = 95th percentile of leave-one-unit-out healthy trial scores; FPR from nested leave-one-unit-out; pass = TPR ≥ 80% and measured FPR ≤ 15%; 85th percentile reported only. Keep the Wilcoxon, AUC and bootstrap wording.
- Under "Open conflicts", remove the "H1a pools the injected units" and "H2a FPR" bullets only after the researchers confirm the SharePoint draft is updated. Keep the H2b bullet.

---

## Done when

- Edits 1–17 are in the SharePoint draft.
- The draft nowhere says H2a uses a fixed 5% FPR, and has no FPR equation based on pre-injection trials.
- H2b is unchanged.

## Not covered (decide separately)

- H2b rewrite; it should use the threshold defined here.
- H2a: pooled AUC compares trials across units, so differences in unit baselines can affect it.
- H2a: a bootstrap that resamples units is very weak with only one or two injected units.
- How model settings (hyperparameters) are chosen; they should be fixed before injected results are seen.
- Table 3.10 lists a paired bootstrap for H1b, but the H1b section uses a Wilcoxon test.
- 3.4 Model Evaluation still describes supervised metrics and a Friedman test.
- What H1a does if only one injected unit is available.


