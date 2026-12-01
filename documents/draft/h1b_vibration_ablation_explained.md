# H1b — Vibration Ablation (Detailed Explanation)

## The one-sentence idea

H1b asks one question:

> **Does adding vibration make the fault show up more clearly than ambient, thermal, and current alone?**

It does **not** ask whether vibration by itself is significant.
It asks whether vibration **adds information** to the base features.

## Design at a glance

| Item | Choice |
|---|---|
| Data | Faulty set only (pre- and post-injection trials) |
| Base variant | Ambient + thermal + current groups |
| Vibration variant | Base groups + vibration group |
| Airflow | Held out of both variants, so the comparison isolates vibration |
| Feature handling | Absolute z-scores, standardized with healthy mean and SD |
| Pairs per test | 10 |
| Direction convention | **post − pre** everywhere |
| Test | One-sided Wilcoxon signed-rank |
| Multiplicity | Holm correction across the 3 fault types, per injected unit |
| Robustness check | Isolation Forest scores in place of z-scores |

---

## Step 1: Six window scores → one trial score

A trial is a 1-minute recording, split into six 10-second windows.

Each feature is standardized with the **healthy** mean and SD, then made absolute:

$$
z_{w,f} = \left| \frac{x_{w,f} - \mu_f}{\sigma_f} \right|
$$

**Average within each sensor group first, then across groups.** This gives every group the same weight, no matter how many features it has. Vibration therefore carries a fixed share of the score and is not diluted or inflated by feature count.

$$
g_{w,G} = \operatorname{mean}_{f \in G}\, z_{w,f}
$$

$$
s_{w,v} = \operatorname{mean}_{G \in \mathcal{G}_v}\, g_{w,G}, \qquad v \in \{\text{base}, \text{vib}\}
$$

where the groups used by each variant are

$$
\mathcal{G}_{\text{base}} = \{\text{amb}, \text{therm}, \text{curr}\}, \qquad
\mathcal{G}_{\text{vib}} = \mathcal{G}_{\text{base}} \cup \{\text{vibr}\}
$$

The trial score is the **median** of the six window scores:

$$
S_{t,v} = \operatorname{median}(s_{1,v}, s_{2,v}, \ldots, s_{6,v}), \quad v \in \{\text{base}, \text{vib}\}
$$

The same pipeline is applied to the healthy dataset so each variant has healthy trial scores.

---

## Step 2: Normalize the trial scores

The two variants average different numbers of groups, so their scores sit on different scales. Each variant's trial score is divided by its own healthy-trial standard deviation:

$$
\tilde{S}_{v,i} = \frac{S_{v,i}}{\sigma_v}, \quad v \in \{\text{base}, \text{vib}\}
$$

- $\sigma_v$ is the SD of the healthy trial scores for that variant.
- After normalization, 1.0 means "one normal trial-to-trial spread."
- Only scaling is needed here. Any baseline offset between variants cancels in the pre/post subtraction in Step 3.

---

## Step 3: Per-pair jump

For each matched pre/post pair $i$ (10 pairs), compute how much the score rose after the fault:

$$
d_{\text{base},i} = \tilde{S}_{\text{base},i}^{\text{post}} - \tilde{S}_{\text{base},i}^{\text{pre}}
$$

$$
d_{\text{vib},i} = \tilde{S}_{\text{vib},i}^{\text{post}} - \tilde{S}_{\text{vib},i}^{\text{pre}}
$$

> **Note on pairing.** Pre trial $i$ and post trial $i$ are paired by trial index. They are not physically linked recordings. Under $H_0$ the differences are still exchangeable, so the signed-rank test remains valid. Trials within one visit are also not fully independent (same session, autocorrelated), which is a limitation to state in the paper.

---

## Step 4: Compare the two variants

$$
\delta_i = d_{\text{vib},i} - d_{\text{base},i}
$$

- $\delta_i > 0$: vibration made the fault more visible for that pair.
- $\delta_i < 0$: vibration made it less visible.
- $\delta_i = 0$: no difference.

The effect size, reported descriptively, is:

$$
\Delta_{\text{diff}} = \operatorname{median}(\delta_1, \ldots, \delta_{10})
$$

---

## Step 5: The test — one-sided Wilcoxon signed-rank

$$
H_0: \operatorname{median}(\delta) \le 0
\qquad
H_1: \operatorname{median}(\delta) > 0
$$

- One test per fault type, so 3 tests per injected unit.
- Holm correction across those 3. The strictest cutoff is $0.05/3 \approx 0.0167$.
- With 10 pairs, the smallest possible one-sided exact p-value is $1/2^{10} \approx 0.001$.
- To clear $0.0167$ the sum of the negative ranks must be **≤ 6** (exact p = 0.0137; a sum of 7 gives 0.0186, which fails).
- Zero differences are dropped and reduce $n$, so report how many nonzero pairs each test used.

---

## Step 6: Decision rule

H1b is supported for a fault type if the **Holm-adjusted one-sided Wilcoxon p-value is below 0.05**.

Report $\Delta_{\text{diff}}$ (the median $\delta$) alongside the p-value so the result is not only a significance statement.

---

## Step 7: Robustness check

Repeat everything with **Isolation Forest** scores instead of z-scores. Report both side by side. This checks agreement and is not an additional hypothesis test.

---

## Worked example

### One window, group-level averaging

Base variant, one window, mean $|z|$ per group:

```text
ambient: 0.70   thermal: 0.90   current: 0.80
window score = (0.70 + 0.90 + 0.80) / 3 = 0.80
```

### Six window scores → one trial score

Base variant, pre trial, six window scores:

```text
0.75, 0.82, 0.78, 0.84, 0.80, 0.86
sorted: 0.75, 0.78, 0.80, 0.82, 0.84, 0.86
median: (0.80 + 0.82) / 2 = 0.81
```

Pretend the healthy trial-score SDs are $\sigma_{\text{base}} = 0.8$ and $\sigma_{\text{vib}} = 0.9$. Then the normalized base pre trial score is:

$$
\tilde{S}_{\text{base}} = \frac{0.81}{0.8} \approx 1.01
$$

### Ten matched pairs (already normalized)

| Pair | Base pre | Base post | Vib pre | Vib post |
|---:|---:|---:|---:|---:|
| 1 | 1.01 | 1.38 | 0.81 | 1.40 |
| 2 | 1.05 | 1.42 | 0.84 | 1.45 |
| 3 | 0.98 | 1.35 | 0.79 | 1.38 |
| 4 | 1.03 | 1.40 | 0.83 | 1.42 |
| 5 | 1.00 | 1.39 | 0.80 | 1.41 |
| 6 | 1.04 | 1.45 | 0.82 | 1.46 |
| 7 | 1.02 | 1.37 | 0.82 | 1.38 |
| 8 | 0.99 | 1.36 | 0.80 | 1.39 |
| 9 | 1.06 | 1.43 | 0.85 | 1.44 |
| 10 | 1.01 | 1.41 | 0.81 | 1.42 |

### Per-pair jumps

$$
d_{\text{base},i} = \text{post} - \text{pre}, \quad
d_{\text{vib},i} = \text{post} - \text{pre}, \quad
\delta_i = d_{\text{vib},i} - d_{\text{base},i}
$$

| Pair | $d_{\text{base}}$ | $d_{\text{vib}}$ | $\delta$ |
|---:|---:|---:|---:|
| 1 | 0.37 | 0.59 | 0.22 |
| 2 | 0.37 | 0.61 | 0.24 |
| 3 | 0.37 | 0.59 | 0.22 |
| 4 | 0.37 | 0.59 | 0.22 |
| 5 | 0.39 | 0.61 | 0.22 |
| 6 | 0.41 | 0.64 | 0.23 |
| 7 | 0.35 | 0.56 | 0.21 |
| 8 | 0.37 | 0.59 | 0.22 |
| 9 | 0.37 | 0.59 | 0.22 |
| 10 | 0.40 | 0.61 | 0.21 |

### Test and decision

All ten $\delta$ values are positive, so the sum of negative ranks is 0 and the one-sided exact p-value is $1/1024 \approx 0.001$. That is below the strictest Holm cutoff of 0.0167. The median $\delta$ is 0.22. H1b is supported for this fault type.

---

## The key point

The trial score is always the **median of the six window scores**, and each window score is the **mean of group means**. H1b uses those trial scores to compute a **per-pair jump** and tests whether vibration made that jump bigger. It does not test whether vibration by itself is significant. The one-sided Wilcoxon is the only formal test.

Airflow is held out of both variants so the comparison isolates vibration. The primary analysis uses z-score variant scores, and Isolation Forest is a robustness check.

## Limitations to state

- With 1–2 injected units, the result shows that vibration helps on those specific units and faults. It does not prove generalization.
- Trials within one visit are autocorrelated, so the 10 pairs are not 10 fully independent observations.
- Power is limited at $n = 10$ under Holm: a fault effect must be consistent across nearly all pairs to be detected.
