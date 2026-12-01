# H2b — PCA Non-Inferiority (Detailed Explanation)

## The one-sentence idea

H2b asks:

$$
\text{Can a smaller PCA-reduced feature set perform almost as well as the full 20-feature set?}
$$

It does **not** ask whether PCA is better. It asks whether PCA is **good enough** — without a meaningful loss in detection or unit-level ranking.

---

## Step 1: Same model, two feature sets

H2b uses the **best model from H2a**, defined as the model with the highest macro-averaged AUC. That same model is trained twice:

1. on the **full 20-feature** set
2. on the **PCA-reduced** feature set

The model family, hyperparameters, and training procedure are kept the same. Only the feature representation changes.

---

## Step 2: Fit PCA on healthy training windows only

PCA is fitted on the healthy training windows. It is **never fitted** on injected units.

$$
X_{\text{PCA}} = X W_k
$$

- \(X\) = window-level feature matrix
- \(W_k\) = first \(k\) principal components
- \(k\) = smallest number of components with at least 95% cumulative variance

The same \(k\) is used for the full-vs-PCA comparison.

---

## Step 3: Model trial scores for both variants

For each variant, the model scores every window and produces one trial score per trial:

$$
S_{t,\text{full}} = \operatorname{median}(s_{1,\text{full}}, s_{2,\text{full}}, \ldots, s_{6,\text{full}})
$$

$$
S_{t,\text{PCA}} = \operatorname{median}(s_{1,\text{PCA}}, s_{2,\text{PCA}}, \ldots, s_{6,\text{PCA}})
$$

- One trial score per trial
- Median of the six window scores
- Higher score = more abnormal

These are **model-based trial scores**, not z-score trial scores.

---

## Step 4: Set thresholds for both variants

Each variant gets its own threshold, set from a healthy set that is **not** the same set used to measure FPR:

$$
\tau_{\text{full}} = Q_{0.95}(S_{\text{full},h})
$$

$$
\tau_{\text{PCA}} = Q_{0.95}(S_{\text{PCA},h})
$$

This gives both variants an expected FPR of 5%.

---

## Step 5: Compare TPR

The TPR difference is:

$$
\Delta_{\text{TPR}} = \mathrm{TPR}_{\text{PCA}} - \mathrm{TPR}_{\text{full}}
$$

TPR non-inferiority is reported as a diagnostic, but it does not gate the decision, because one lost detection changes TPR by 10 percentage points.

---

## Step 6: How AUC is computed

AUC is the probability that a randomly chosen faulty trial receives a higher anomaly score than a randomly chosen healthy trial:

$$
\mathrm{AUC} = P\left(S^{+} > S^{-}\right)
$$

With \(n_+\) faulty trials and \(n_-\) healthy trials, the sample estimate is the Mann–Whitney \(U\) statistic divided by \(n_+ n_-\):

$$
\mathrm{AUC} = \frac{1}{n_+ n_-} \sum_{i=1}^{n_+} \sum_{j=1}^{n_-} \left[ \mathbf{1}\left(S_i^{+} > S_j^{-}\right) + \tfrac{1}{2}\,\mathbf{1}\left(S_i^{+} = S_j^{-}\right) \right]
$$

The indicator counts a correctly ordered pair as \(1\), a tie as \(0.5\), and a reversed pair as \(0\).

The same quantity is the area under the receiver operating characteristic (ROC) curve. Sweep a threshold \(\tau\) across all observed trial scores and record, at each \(\tau\):

$$
\mathrm{TPR}(\tau) = \frac{\#\{S^{+} \ge \tau\}}{n_+}, \qquad
\mathrm{FPR}(\tau) = \frac{\#\{S^{-} \ge \tau\}}{n_-}
$$

The ROC curve plots $\mathrm{TPR})$ against \(\mathrm{FPR}(\tau)\), and its area is computed by the trapezoidal rule over the ordered thresholds:

$$
\mathrm{AUC} = \sum_{k} \left( \mathrm{FPR}_{k+1} - \mathrm{FPR}_{k} \right) \frac{\mathrm{TPR}_{k+1} + \mathrm{TPR}_{k}}{2}
$$

Four properties matter for H2b:

- **Threshold-free.** AUC does not use the threshold from Step 4. It integrates over every possible threshold, so it is not distorted by where the 5% FPR cut happens to fall.
- **Same trial sets.** Both variants are scored on the same faulty and healthy trials, so the only thing that changes is the feature representation.
- **Orientation.** Scores must already be oriented so that higher means more abnormal; otherwise the AUC would come out below \(0.5\).
- **Scale.** \(0.5\) is chance and \(1.0\) is perfect separation. A difference of \(0.03\) is the non-inferiority margin.

### In H2b

AUC is computed separately for each injected unit \(u\), because the decision rule is per unit:

- **Positives** \(S^{+}\): the post-injection trials of unit \(u\), pooled across the three fault types.
- **Negatives** \(S^{-}\): the held-out healthy trials from the other units, never unit \(u\)'s own healthy trials.
- **Variants:** \(\mathrm{AUC}_{\text{full}}\) and \(\mathrm{AUC}_{\text{PCA}}\) use the identical positive and negative trial sets.

The difference is:

$$
\Delta_{\text{AUC}} = \mathrm{AUC}_{\text{PCA}} - \mathrm{AUC}_{\text{full}}
$$

### Worked micro-example

Take five healthy trial scores and five faulty trial scores:

| Healthy \(S^{-}\) | Faulty \(S^{+}\) |
| -----------------:| ----------------:|
| 0.10              | 0.25             |
| 0.20              | 0.42             |
| 0.30              | 0.48             |
| 0.40              | 0.60             |
| 0.50              | 0.70             |

Count the correctly ordered pairs for each faulty score:

| Faulty score | Healthy scores below it | Pairs won |
| ------------:| ----------------------- | ---------:|
| 0.25         | 0.10, 0.20              | 2         |
| 0.42         | 0.10, 0.20, 0.30, 0.40  | 4         |
| 0.48         | 0.10, 0.20, 0.30, 0.40  | 4         |
| 0.60         | all five                | 5         |
| 0.70         | all five                | 5         |

There are \(5 \times 5 = 25\) pairs and \(2 + 4 + 4 + 5 + 5 = 20\) are correctly ordered, so:

$$
\mathrm{AUC} = \frac{20}{25} = 0.80
$$

### Bootstrap interval for ΔAUC

The 90% CI comes from a paired bootstrap that respects the sampling hierarchy. For each replicate \(b = 1, \ldots, B\):

1. Resample healthy units with replacement and take their healthy trials as the negative set.
2. Within the injected unit and each fault type, resample the matched post-injection trials with replacement.
3. Recompute \(\mathrm{AUC}_{\text{full}}^{(b)}\), \(\mathrm{AUC}_{\text{PCA}}^{(b)}\), and \(\Delta_{\text{AUC}}^{(b)}\).

The interval is the 5th to 95th percentile of the \(\Delta_{\text{AUC}}^{(b)}\) distribution. Windows are never resampled, and injected units are never resampled into each other.

AUC is the gating metric because it uses all thresholds and therefore has much finer resolution than TPR at a single 5% FPR cut, where one lost detection moves TPR by 10 percentage points.

---

## Step 7: McNemar's test

Apply the exact McNemar test to the paired binary trial outcomes at the same threshold.

For each trial, each variant is either correct or incorrect. Build the 2×2 table:

|                  | PCA correct | PCA wrong |
| ---------------- | -----------:| ---------:|
| **Full correct** | a           | b         |
| **Full wrong**   | c           | d         |

McNemar's statistic is:

$$
\chi^2 = \frac{(b-c)^2}{b+c}
$$

Here:

- \(b\) = full correct, PCA wrong
- \(c\) = full wrong, PCA correct

The primary McNemar uses faulty trials only, testing TPR parity. The secondary McNemar uses held-out healthy trials only, testing FPR parity. Healthy trials from the same unit are not independent, so the healthy-trial McNemar is treated as descriptive.

McNemar is **reported but does not decide** the outcome.

---

## Step 8: Unit-level ranking check

As a gating condition, compute each unit's median trial score under the full and PCA variants using **leave-unit-out scoring**: standardization, PCA, and the model are all refit inside each fold.

Then correlate the unit-level median scores across the 20–35 units:

$$
\rho_s = \operatorname{corr}(\operatorname{rank}(S_{\text{full}}), \operatorname{rank}(S_{\text{PCA}}))
$$

The ranking is of **healthy units' normal-score levels**, not of injected faults, because only 1–2 units are injected.

The CI for \(\rho\) is computed by **bootstrap over units**, since units are the sampling unit for this check.

---

## Step 9: Bootstrap hierarchy

Resample **matched trials within each unit × fault type**.

- Never resample windows.
- Never resample across injected units.
- The only resampling that crosses units is the healthy-by-unit resampling used for the AUC's healthy set and the bootstrap over units for the ranking CI.

For each injected unit's AUC, use held-out healthy trials from other units plus that unit's post-injection trials. The primary analysis resamples healthy trials by unit; the fixed-healthy version is reported as a sensitivity check. The bootstrap resamples the matched post-injection trials within each unit × fault type.

---

## Step 10: Decision rule

H2b is supported if all of these hold:

1. **Non-inferiority:** for every available injected unit, the lower bound of the 90% paired-bootstrap CI for \(\Delta_{\text{AUC}} = \mathrm{AUC}_{\text{PCA}} - \mathrm{AUC}_{\text{full}}\) is above \(-0.03\).
2. **Ranking:** the point estimate of the leave-unit-out Spearman \(\rho\) is at least \(0.90\), with its CI reported.

Per-fault TPR non-inferiority within \(-3\) pp and exact McNemar tests are **reported as diagnostics** and do not decide the outcome.

If the AUC interval spans \(-0.03\), report H2b as **inconclusive**, not as parity. If the upper bound of the \(\Delta_{\text{AUC}}\) interval is below \(-0.03\), report H2b as **not supported**. If \(\rho \ge 0.90\) but its lower bound is below \(0.90\), report H2b as **supported, with the ranking flagged as marginal**. If \(\rho < 0.90\) while the AUC condition passes, report H2b as **not supported for unit-level ranking** and state that the ranking condition measures a different property from detection.

If two injected units disagree, report H2b as supported for one unit and not supported for the other. Do not merge them into one verdict.

---

## Step 11: Robustness and contingency

- If the airflow sensor fails validation, H2b is **rerun on the 18-feature set** and the deviation is documented.
- The H2a winner was chosen by macro-averaged AUC on the same injected-unit data reused in H2b. This favors both variants equally, but it is still a selection-biased starting point and is stated as a limitation.

---

## Worked example

Pretend the full model produces these AUC values:

```text
full AUC = 0.90
PCA AUC  = 0.885
```

Then:

$$
\Delta_{\text{AUC}} = 0.885 - 0.90 = -0.015
$$

Suppose the 90% CI for \(\Delta_{\text{AUC}}\) is \([-0.025, 0.005]\). The lower bound is above \(-0.03\), so the AUC condition passes.

Suppose the leave-unit-out Spearman \(\rho\) is \(0.92\) with a CI of \([0.84, 0.96]\). The point estimate is at least \(0.90\), so the ranking condition passes, but the lower bound is below \(0.90\), so the ranking is **flagged as marginal**.

Overall verdict: **supported, with the ranking flagged as marginal**.

---

## Important points

- PCA is fitted on **healthy training windows only**. Injected units never influence the components.
- The model family and hyperparameters are **identical** across the two variants. Only the feature representation changes.
- The full model uses all 20 features; the PCA model uses \(k\) components with at least 95% cumulative variance.
- The thresholds are set **per variant** from a healthy set that is not the same set used to measure FPR.
- \(\Delta_{\text{TPR}}\) and McNemar's test measure different things: \(\Delta_{\text{TPR}}\) measures the size of the performance gap, while McNemar tests whether the two variants disagree systematically.
- The model scores are **not comparable across variants** in raw units. Comparisons use TPR, AUC, and rankings.
- H2b reuses the **best model from H2a** (highest macro-averaged AUC). It is not a comparison of different model families.
