# H2a — Model Comparison and Fault Detection (Detailed Explanation)

## The core idea

H2a asks two separate questions:

1. **Gate — does any model detect the faults?** At least one model must both raise its trial score after injection and detect injected faults at TPR ≥ 80% with FPR ≤ 15%.
2. **Selection — which model is best?** The winner is the model with the highest **macro-averaged AUC**.

The gate is answered by the paired Wilcoxon test and the TPR/FPR operating points. The winner is answered by AUC. These are different questions, and a model can win on AUC while still missing the 80% TPR requirement.

H2a uses **model-based trial scores**, not the z-score group scores from H1a.

---

## Step 1: Four model trial scores

Each of the four models sees all 20 features for one 10-second window and outputs one anomaly score. A trial has six windows, so the trial score is the median of the six model outputs:

$$
S_{t,m} = \operatorname{median}(s_{1,m}, s_{2,m}, \ldots, s_{6,m})
$$

- \(S_{t,m}\) = trial score for model \(m\)
- \(s_{w,m}\) = model's anomaly output for window \(w\)
- \(m\) = Isolation Forest, One-Class SVM, GMM, or Autoencoder

So one trial can have up to **four model trial scores**, one per model.

The four models are trained on **healthy windows only**. Injected units are never used for training, and they are never used to set the detection thresholds.

---

## Step 2: Two jobs, two metrics

H2a has two jobs, and they should not be collapsed into one number.

| Job | Question | Metric | Role |
|---|---|---|---|
| **Gate** | Does at least one model detect the injected faults? | Holm-adjusted Wilcoxon p, TPR, FPR | Decides whether H2a is supported |
| **Selection** | Which model is the best detector? | Macro-averaged AUC | Decides the H2a winner |

AUC is the selection metric because it is **threshold-free** and **invariant to monotone transformations**. Each model's raw score lives on its own scale — an Isolation Forest score of 0.62 and a GMM score of −12.4 mean different things — so raw scores cannot be compared across models. AUC compares only the ranking of trials within a model, which is the one thing that is fair across model families.

AUC does **not** replace the gate. A model can have a high AUC and still miss 80% TPR at 15% FPR, because AUC averages over the whole ROC curve while the operating point sits at the low-FPR corner. Both results are reported.

---

## Step 3: Part 1 — Pre/post separation (gate)

For each model and fault type, compare the pre and post model trial scores.

For pair \(i\):

$$
d_i = S_{\text{post},i} - S_{\text{pre},i}
$$

Then run a one-sided Wilcoxon signed-rank test:

$$
H_0: \operatorname{median}(d) \le 0
$$

$$
H_1: \operatorname{median}(d) > 0
$$

This asks whether the model's score goes up after the fault.

A Holm correction is applied across the **12 model × fault tests per injected unit** (4 models × 3 faults). The family is 12, not 4, because each model is tested on three faults; correcting across all 12 controls the "at least one model" union. Units are analyzed separately and are never pooled.

---

## Step 4: Part 2 — Detection performance (gate)

A model score is a continuous number, not a yes/no fault flag. To turn it into a detector, a **threshold** is needed.

### Threshold from held-out healthy units

The threshold is set from **held-out healthy trial scores** — healthy units that were not used to fit the model and are not the injected unit's own pre-injection trials:

$$
\tau_m^{(5\%)} = Q_{0.95}(S_{m,h})
$$

$$
\tau_m^{(15\%)} = Q_{0.85}(S_{m,h})
$$

- \(Q_{0.95}\) = 95th percentile → expected FPR of 5%
- \(Q_{0.85}\) = 85th percentile → expected FPR of 15%
- \(S_{m,h}\) = held-out healthy trial scores for model \(m\)

The 5% point is the **stricter** operating point. The 15% point is the **upper-bound ceiling** used by the H2a gate.

### TPR and FPR

Once the threshold is set, every trial is either above or below it.

$$
\mathrm{TPR} = \frac{TP}{TP + FN}
$$

$$
\mathrm{FPR} = \frac{FP}{FP + TN}
$$

- \(TP\) = post-injection trials above threshold
- \(FN\) = post-injection trials below threshold
- \(FP\) = held-out healthy trials above threshold
- \(TN\) = held-out healthy trials below threshold

In plain words:

- **TPR** = "how many real faults did the model catch?"
- **FPR** = "how many healthy units did it wrongly flag?"

Because the held-out healthy set has a finite number of trials, FPR moves in steps of \(1/n_-\). That coarseness is one more reason AUC, not TPR at a single cut, should choose the winner.

---

## Step 5: AUC — how the best model is chosen

### 5.1 Definition

AUC is the probability that a randomly chosen post-injection trial receives a higher anomaly score than a randomly chosen healthy trial:

$$
\mathrm{AUC} = P\left(S^{+} > S^{-}\right)
$$

With \(n_+\) post-injection trials and \(n_-\) healthy trials, the sample estimate is the Mann–Whitney \(U\) statistic divided by \(n_+ n_-\):

$$
\mathrm{AUC} = \frac{1}{n_+ n_-} \sum_{i=1}^{n_+} \sum_{j=1}^{n_-} \left[ \mathbf{1}\left(S_i^{+} > S_j^{-}\right) + \tfrac{1}{2}\,\mathbf{1}\left(S_i^{+} = S_j^{-}\right) \right]
$$

The indicator counts a correctly ordered pair as \(1\), a tie as \(0.5\), and a reversed pair as \(0\).

- \(0.5\) = chance
- \(1.0\) = perfect separation
- Scores must already be oriented so that higher means more abnormal; otherwise AUC comes out below \(0.5\).

This is the same quantity as the area under the ROC curve, and the same Mann–Whitney \(U\) statistic that underlies the rank-sum test. That link is deliberate: AUC is a rank statistic, not a model-specific score.

### 5.2 Which trials are positives and negatives

**Primary AUC (model selection):**

- **Positives \(S^{+}\)**: the post-injection trials of the injected unit. For the primary per-fault AUC, positives are restricted to one fault type at a time; for a descriptive overall AUC, they are pooled across the three faults.
- **Negatives \(S^{-}\)**: held-out healthy trials from units that were **not** used to train the model. Never the injected unit's own pre-injection trials, and never the training windows.

Using held-out healthy units matches the threshold set, prevents leakage, and measures generalization rather than within-unit drift. The primary selection metric is the macro-average of the three per-fault AUCs, not the pooled AUC; the pooled value is reported for continuity with the ROC interpretation.

**Paired AUC (diagnostic):**

Because H2a's gate is paired, the same data can also be summarized as a within-unit concordance. For each matched pre/post pair:

$$
\mathrm{AUC}_{\text{paired},m,f} = \frac{1}{n_{\text{pair}}} \sum_{i=1}^{n_{\text{pair}}} \left[ \mathbf{1}\left(S_{\text{post},i} > S_{\text{pre},i}\right) + \tfrac{1}{2}\,\mathbf{1}\left(S_{\text{post},i} = S_{\text{pre},i}\right) \right]
$$

This is the fraction of pairs where the post score is higher than the pre score. It is reported per model × fault and averaged, because it matches the Wilcoxon design. It is **not** the primary selection metric: with only 2 injected units and 9–10 pairs per unit, it is coarse and ignores the healthy fleet.

### 5.3 Per-fault AUC and the macro-average

AUC is computed separately for each fault type:

$$
\mathrm{AUC}_{m,f} = P\left(S^{+}_{f} > S^{-}\right)
$$

The primary selection metric is the unweighted mean of the three fault-specific AUCs:

$$
\mathrm{AUC}_{\text{macro},m} = \frac{1}{3}\sum_{f=1}^{3}\mathrm{AUC}_{m,f}
$$

The macro-average is used so that no single easy fault dominates the ranking. A model that is strong on one fault and at chance on another should be flagged, not rewarded for the easy case. The three per-fault AUCs are always reported alongside the macro-average.

### 5.4 Bootstrap interval and model comparison

With a small number of units, an AUC difference of 0.03–0.05 is noise. The point estimate alone is not enough to name a winner.

The 95% interval for each AUC comes from a bootstrap that respects the sampling hierarchy. For each replicate \(b = 1, \ldots, B\):

1. Resample **healthy units** with replacement and use their held-out healthy trial scores as the negative set.
2. Within each injected unit and fault type, resample the matched post-injection trials with replacement as the positive set.
3. Recompute \(\mathrm{AUC}_{m,f}^{(b)}\) and \(\mathrm{AUC}_{\text{macro},m}^{(b)}\) for **all four models on the same draw**.

The interval is the 2.5th to 97.5th percentile of the bootstrap distribution. Windows are never resampled. Trials from the same unit are never treated as independent.

Models are compared with a **paired** bootstrap of the difference against the top model:

$$
\Delta\mathrm{AUC}_{m} = \mathrm{AUC}_{\text{macro},m} - \mathrm{AUC}_{\text{macro},\text{top}}
$$

The same bootstrap draw is used for every model, so the comparison is paired. A model is reported as **statistically tied** with the top model when the 95% interval for \(\Delta\mathrm{AUC}_{m}\) includes 0. A single winner is named only when the interval excludes 0.

Because the top model is selected from the same data, the comparison is optimistic. The winner is confirmed on held-out units with the leave-one-unit-out (LOUO) folds, or the in-sample AUC is explicitly labelled as a selection-biased estimate.

With only 2 injected units, resampling injected units is nearly degenerate. The healthy-unit bootstrap captures uncertainty in the healthy set; uncertainty in the injected units is reported separately as per-unit AUCs, and the limitation is stated.

### 5.5 Partial AUC

Overall AUC can be high because of good performance in the high-FPR region where the detector never operates. The partial AUC over the operating region is reported as a secondary metric:

$$
\mathrm{pAUC} = \int_{0}^{0.15} \mathrm{TPR}(\mathrm{FPR})\, d\mathrm{FPR}
$$

It is standardized so that chance maps to \(0.5\) and perfect separation maps to \(1.0\):

$$
\mathrm{pAUC}^{\text{std}} = 0.5 + \frac{\mathrm{pAUC} - 0.075}{0.075} \times 0.5
$$

The chance area is \(0.15 \times 0.5 = 0.075\). The partial AUC never decides the winner; it checks that the AUC winner is also strong where the 5% and 15% thresholds actually sit.

### 5.6 AUC as an effect size

AUC is a common-language effect size: the probability that a random post-injection trial scores higher than a random healthy trial. It is reported alongside the rank-biserial correlation from the Wilcoxon test. State that \(0.5\) is chance. A minimum viability level of \(\mathrm{AUC} \ge 0.8\) is a reasonable starting point, but it is a substantive threshold to confirm with the adviser, not an automatic gate.

---

## Step 6: Decision rule

H2a has a **support rule** and a **selection rule**.

### Support rule (gate)

H2a is supported if **at least one model** does **both** of these:

1. Has a Holm-adjusted pre/post p-value below 0.05 across the 12 model × fault tests per injected unit.
2. Achieves TPR ≥ 80% with FPR ≤ 15%.

The 5% FPR result is reported as the stricter operating point.

### Selection rule (winner)

The best model is the one with the **highest macro-averaged AUC**.

- Each AUC carries a 95% bootstrap interval that resamples healthy units and matched post-injection trials.
- Models whose \(\Delta\mathrm{AUC}\) interval against the top model includes 0 are reported as **statistically tied**, not ranked.
- Ties are broken by TPR at 5% FPR, then by simplicity or inference cost.
- If the AUC winner is not the model that passes the gate, both results are reported explicitly. Do not silently substitute one for the other.

### Multiplicity and selection bias

- The gate family is 12 tests per injected unit, Holm-corrected. The selection family is the 3 comparisons against the top model; report Holm-adjusted bootstrap p-values or state that the intervals are descriptive.
- Choosing the winner by AUC and then testing that same winner on the same data is optimistic. Confirm the winner on held-out units (LOUO) or label the in-sample AUC as selection-biased.

### Suggested wording for the thesis

> The best model is the one with the highest macro-averaged AUC (post-injection vs. held-out healthy trials, unit-clustered bootstrap 95% CI). Models whose AUC difference from the top model has a CI including 0 are reported as statistically tied. H2a is supported if at least one model has a Holm-adjusted pre/post p < 0.05 and TPR ≥ 80% at FPR ≤ 15%. The 5% FPR result is reported as the stricter operating point. Partial AUC (FPR ≤ 15%) is reported as a secondary metric.

---

## Step 7: Worked example

### Threshold example

Pretend the held-out healthy trial scores for Isolation Forest are:

```text
0.50, 0.52, 0.54, 0.56, 0.58, 0.60, 0.62, 0.64, 0.66, 0.68
```

The 95th percentile is approximately 0.67, so:

$$
\tau_{\text{IF}}^{(5\%)} \approx 0.67
$$

Now pretend the post-injection trial scores for the same model are:

```text
0.70, 0.75, 0.72, 0.80, 0.78, 0.85, 0.76, 0.82, 0.74, 0.88
```

All ten post trials are above 0.67, so:

$$
\mathrm{TPR} = \frac{10}{10} = 100\%
$$

If two of the held-out healthy trials were also above 0.67:

$$
\mathrm{FPR} = \frac{2}{10} = 20\%
$$

That would fail the 15% ceiling. At the 5% operating point the threshold would be slightly higher, and fewer healthy trials would be flagged.

### AUC example

Take five healthy trial scores and five post-injection trial scores:

| Healthy \(S^{-}\) | Post \(S^{+}\) |
| -----------------:| --------------:|
| 0.10              | 0.25           |
| 0.20              | 0.42           |
| 0.30              | 0.48           |
| 0.40              | 0.60           |
| 0.50              | 0.70           |

There are \(5 \times 5 = 25\) healthy–post pairs. The post scores beat 2, 4, 4, 5, and 5 healthy scores respectively, so 20 pairs are correctly ordered:

$$
\mathrm{AUC} = \frac{20}{25} = 0.80
$$

If the three fault-specific AUCs are 0.90, 0.82, and 0.74, the macro-average is:

$$
\mathrm{AUC}_{\text{macro}} = \frac{0.90 + 0.82 + 0.74}{3} = 0.82
$$

The 0.74 fault is flagged as the weak case even though the macro-average looks acceptable.

### Model-comparison example

Suppose the top model has \(\mathrm{AUC}_{\text{macro}} = 0.86\). A challenger has 0.83, so \(\Delta\mathrm{AUC} = -0.03\). If its 95% bootstrap interval is \([-0.08, 0.02]\), the interval includes 0 and the two models are **tied**. If another challenger has \(\Delta\mathrm{AUC} = -0.05\) with interval \([-0.09, -0.01]\), that interval excludes 0 and the top model is **separable** from it.

---

## Step 8: Important points

- The model scores are **not comparable across models** in raw units. Comparisons use AUC, TPR, FPR, and rankings.
- Injected units are **never used for training or threshold selection**.
- The threshold is set from **held-out healthy units**, not training windows.
- Primary AUC negatives are **held-out healthy trials from other units**, never the injected unit's own pre-injection trials and never training windows.
- AUC is computed **per fault** and **macro-averaged**; the per-fault values are always reported.
- Bootstrap resampling respects the hierarchy: healthy units are resampled for the negative set, and matched post-injection trials are resampled within unit × fault. Windows are never resampled.
- With only 2 injected units, injected-unit uncertainty is limited. Report per-unit AUCs and state the limitation.
- The AUC winner is confirmed on held-out units (LOUO) or labelled as a selection-biased in-sample estimate.
- H2a is the model comparison; H2b (PCA) and H3 (PMV) reuse the best model from H2a.
- H2a does not use the five H1a group scores. It uses all 20 features directly, so it can learn interactions between sensor groups.

---

## The key point

H2a is the **model comparison** step. It asks which of the four unsupervised models is the best detector, using two kinds of evidence:

1. **Gate — separation and detection:** does the model's trial score go up after the fault (Wilcoxon), and does it catch at least 80% of faults while wrongly flagging at most 15% of healthy units (TPR/FPR at a threshold set from held-out healthy data)?
2. **Selection — discrimination:** which model has the highest macro-averaged AUC, and is that advantage larger than the bootstrap uncertainty?

The model does **not** average the five H1a group scores. It sees all 20 features directly and produces its own anomaly score per window. The trial score is the median of the six model window scores, and the test operates at the trial level, not the window level.

AUC leads the selection because it uses every threshold and is fair across models with different score scales. TPR at 5% and 15% FPR remains the operating-point check, and partial AUC over FPR ≤ 15% is the secondary check. The winner of H2a is then reused in H2b (PCA non-inferiority) and H3 (PMV parity).
