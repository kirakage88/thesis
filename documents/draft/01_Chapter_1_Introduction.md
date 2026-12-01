# Chapter I: Introduction

> **STAGED DRAFT — hypotheses aligned with Section 3.1.7 (22 November 2026).**
> Every hypothesis below states the same test and decision rule used in the statistical-analysis and experimental-procedures sections. If Chapter 1 and Chapter 3 ever disagree, Chapter 3 is authoritative.
>
> **Title alternatives (JRP task, needs adviser re-approval):**
>
> **Option A (primary):** DEVELOPMENT OF A PREDICTIVE MAINTENANCE FRAMEWORK USING NON-INVASIVE ANOMALY DETECTION FOR COILED EVAPORATORS IN SPLIT-TYPE AIR CONDITIONING SYSTEMS AT XAVIER UNIVERSITY – ATENEO DE CAGAYAN
>
> **Option B:** DEVELOPMENT OF A PREDICTIVE MAINTENANCE FRAMEWORK VIA NON-INVASIVE ANOMALY DETECTION FOR COILED EVAPORATORS IN SPLIT-TYPE AIR CONDITIONING SYSTEMS AT XAVIER UNIVERSITY – ATENEO DE CAGAYAN
>
> **Option C:** DEVELOPMENT OF A NON-INVASIVE ANOMALY DETECTION SYSTEM FOR PREDICTIVE MAINTENANCE OF COILED EVAPORATORS IN SPLIT-TYPE AIR CONDITIONING SYSTEMS AT XAVIER UNIVERSITY – ATENEO DE CAGAYAN
>
> **Approved (original):** DEVELOPMENT OF A PREDICTIVE MAINTENANCE MODEL FOR COILED EVAPORATORS IN SPLIT-TYPE AIR CONDITIONING SYSTEMS INSTALLED IN THE COLLEGE OF ENGINEERING BUILDING, FABER HALL, AND SBM AVR AT XAVIER UNIVERSITY – ATENEO DE CAGAYAN
>
> Changes: "Model" → "Framework" (matches the four-model architecture plus the conditional supervised secondary); added "Non-Invasive Anomaly Detection" to signal the actual methodology; removed specific building names from the title (locations appear in 1.5). ⚠️ Requires adviser re-approval — the title deviates from the approved proposal.

---

## 1.1 Background of the Study

Air conditioning is essential for thermal comfort in hot, humid climates like the Philippines, but it accounts for a large share of building energy consumption. Split-type air conditioners are widely used for their efficiency and compact design. The evaporator coil is the critical component — its condition directly affects cooling performance, energy use, and system lifespan.

Evaporator coils degrade from dust, corrosion, microbial growth, refrigerant-side faults, and poor maintenance. Niknami et al. (2024) show that fouling just **30% of an evaporator surface** causes a **13.5% drop in EER**, a **6.4% increase in energy consumption**, and a **19.1% reduction in cooling load**.

Scheduled preventive maintenance ensures regular cleaning every three to four months, but the interval between services creates an information gap: maintenance staff cannot reliably identify which specific units are experiencing early-stage performance degradation between visits without physical disassembly. This study investigates whether a non-invasive sensor system — using only external temperature, electrical, airflow, and vibration measurements, with no evaporator access — can detect anomalous operating behavior, serving as a complementary triage tool to existing preventive maintenance at Xavier University. As Xavier University develops its Campus of the Future, this study serves as a proof-of-concept for site-specific, non-invasive air-conditioning condition monitoring.

This study aligns with **RA 11285** (Energy Efficiency and Conservation Act), which mandates energy-efficient technologies in both public and private sectors. A triage layer that flags degrading units between scheduled cleanings supports the law's intent by recovering cooling capacity that would otherwise be lost to undetected fouling.

Predictive Maintenance (PdM), powered by AI/ML and IoT, provides a proactive alternative to fixed-interval servicing by analyzing sensor data to anticipate failures before they occur. The system proposed here does not replace scheduled preventive maintenance. It is a diagnostic layer that ranks units by anomaly level so that maintenance staff can direct attention to the units most likely to need service before the next scheduled visit.

**Evaluation strategy.** Because the retrospective known-fault comparison was dropped from the design, the formal validation layer is **controlled fault injection** on separate test units. For each of three fault types — blocked return air, reduced refrigerant, and misaligned fan — trials are recorded before injection, after injection, and after recovery. The pre-injection and post-injection trials form matched pairs, and the analysis asks whether the anomaly score rises from pre to post. This within-unit comparison replaces the earlier known-fault-versus-known-healthy framing, which would have confounded unit identity with fault status.

### Research Questions

1. **RQ1:** Which non-invasive sensor groups — ambient, thermal (inlet, outlet, and coil temperature, including the supply–return differential), current, vibration, and airflow — show the strongest and most consistent increase in anomaly score from pre-injection to post-injection trials under controlled fault injection, and how large is that separation?

2. **RQ2:** Which unsupervised anomaly detection model (Autoencoder, Isolation Forest, One-Class SVM, Gaussian Mixture Model) most reliably separates pre-injection from post-injection operating signatures and detects injected faults at a true positive rate of at least 80% while keeping the false positive rate at or below 15%?

3. **RQ3 (conditional):** Does replacing the raw environmental sensor features with a single composite thermal comfort metric (PMV) preserve anomaly detection performance within three percentage points, provided the DIY airflow sensor is successfully developed and validated?

4. **RQ4:** Does anomaly detection performance generalize to healthy units not seen during model development (leave-one-unit-out evaluation) within five percentage points of full-model performance, and are anomaly scores free of confounding by time since last cleaning, ambient temperature and humidity, sensor kit, and location?

### Hypotheses

<!-- JRP EDIT: Rewritten to match Section 3.1.7. Tests explained:
       - One-sided Wilcoxon signed-rank: does the anomaly score rise from pre to post within matched trials? Non-parametric, paired.
       - Holm step-down: controls the family-wise error rate across a pre-specified set of tests.
       - Paired bootstrap: resamples matched trial pairs to build an interval for an effect; descriptive support for a primary test.
       - TPR / FPR: proportion of post-injection trials flagged / proportion of held-out healthy trials flagged.
       - AUC: probability that a randomly chosen post-injection trial scores above a randomly chosen healthy trial.
       - McNemar: do two paired classifiers disagree more than chance on the same trials?
       - Spearman's rho: rank correlation between anomaly score and a continuous confound.
       - One-way ANOVA: do mean anomaly scores differ across kits or locations?
     All tests are at the trial level. Windows are never treated as independent observations. -->

All hypothesis tests operate on **trial scores**, not on individual windows. A trial is one continuous 60-second recording divided into six non-overlapping 10-second windows; the trial score is the median of the six window scores. The trial is the independent unit of analysis, and the six windows are used only to stabilize the score. Every test below is pre-specified, and the significance level is α = 0.05.

#### RQ1 — Sensor measurement discriminatory power

- **H1a:** At least one sensor group shows a statistically significant increase in anomaly score from pre-injection to post-injection trials, pooled across the two injected units. **Test:** for each of the 5 sensor groups × 3 fault types = 15 combinations, a one-sided Wilcoxon signed-rank test on the paired differences $d_i = S_{\text{post},i} - S_{\text{pre},i}$, with Holm correction across the 15 tests. **Decision rule:** supported for a sensor group if its Holm-adjusted p-value is below 0.05 **and** both units' median differences are positive. <!-- Plain: Does at least one kind of measurement actually get worse when we break the unit on purpose? If nothing moves, the sensor suite is in question and every later experiment is exploratory. -->

  Pooling is used because a per-unit analysis (30 tests, 10 pairs each) can reject only under perfect separation: with 10 pairs the smallest one-sided p-value is 1/2¹⁰ = 0.00098, which is below the first per-unit Holm threshold 0.05/30 = 0.00167, but the next attainable value, 2/2¹⁰ = 0.00195, is above it. Any single discordant pair therefore makes rejection impossible. Pooling the two units gives 20 paired differences per test in the ideal design and 16 in the fallback, with a first-step Holm cutoff of 0.05/15 = 0.0033, and because each difference is computed within a unit, unit-level baselines cancel.

- **H1b:** Adding vibration features to the ambient, thermal, and current features produces a statistically significant improvement in pre/post separation. **Test:** the base variant uses the 15 ambient, thermal, and current features; the vibration variant adds the 3 vibration features (RMS, kurtosis, peak frequency). Airflow is held out of both variants so the comparison isolates vibration. Each variant's trial score is normalized by its healthy-trial standard deviation, and the paired separation difference is $\delta_i = d_{\text{vib},i} - d_{\text{base},i}$. A one-sided exact Wilcoxon signed-rank test on the $\delta_i$ is run separately for each injected unit × fault type, with Holm correction across the 3 fault types within each unit (strictest cutoff 0.05/3 ≈ 0.0167); units are never pooled. **Decision rule:** supported for a fault type if the Holm-adjusted p-value is below 0.05 **and** the 90% paired-bootstrap interval for the difference lies entirely above zero. Overall, supported if at least one fault type meets the rule for an injected unit; if the two criteria disagree, the result is inconclusive. <!-- Plain: Vibration adds something the temperature and electrical channels cannot. If the result is the same with and without vibration, the vibration channel is not earning its place in the sensor suite. -->

#### RQ2 — Unsupervised model performance

- **H2a:** At least one of the four unsupervised models (Isolation Forest, One-Class SVM, Gaussian Mixture Model, Autoencoder) both separates pre- from post-injection trial scores and detects injected faults at TPR ≥ 80% with FPR ≤ 15%, and the best-performing model is identified by macro-averaged AUC. **Test:** a paired one-sided Wilcoxon test on pre/post model trial scores for each model × fault combination, with Holm correction across the 12 tests per injected unit; thresholds at 5% and 15% FPR from held-out healthy trials; AUC computed as the Mann–Whitney U statistic for post-injection versus held-out healthy trials, per fault and macro-averaged, with a 95% unit-clustered bootstrap interval and a paired bootstrap of each model's ΔAUC against the top model. **Decision rule:** supported if at least one model has a Holm-adjusted pre/post p < 0.05 and TPR ≥ 80% at FPR ≤ 15%; the 5% operating point is reported as the stricter result. The best model is the one with the highest macro-averaged AUC; models whose ΔAUC 95% interval includes 0 are reported as statistically tied, with ties broken by TPR at 5% FPR, then by simplicity or inference cost. If the AUC winner is not the gate passer, both results are reported. Partial AUC over FPR ≤ 15% is reported as a secondary metric. <!-- Plain: At least one of the four models works — it separates pre from post, and it catches at least 80% of the faults while flagging no more than 15% of healthy trials. Among the models that work, the winner is the one that ranks faults above healthy trials most reliably (AUC), not the one with the single best threshold score. -->

- **H2b:** A PCA-reduced feature set is non-inferior to the full 20-feature set for anomaly detection and preserves unit-level anomaly ranking. **Test:** PCA retains the smallest number of components reaching 95% cumulative variance; the best H2a model (highest macro-averaged AUC) is trained on the full set and on the reduced set with the same hyperparameters. **Decision rule:** supported if, for every available injected unit, the lower bound of the 90% paired-bootstrap interval for $\Delta \mathrm{AUC} = \mathrm{AUC}_{\text{PCA}} - \mathrm{AUC}_{\text{full}}$ is above −0.03, **and** the leave-unit-out Spearman ρ between unit-level median scores is at least 0.90. Per-fault TPR non-inferiority within −3 pp and the McNemar tests are reported as diagnostics and do not decide the outcome. If the AUC interval spans −0.03, the result is inconclusive rather than parity. <!-- Plain: Simplifying the features with PCA does not break detection, and it still ranks units the same way. The interval rule says "not meaningfully worse"; the rho rule says "the ranking survives." -->

#### RQ3 — Composite thermal comfort metric (conditional)

- **H3 (conditional):** Replacing the raw environmental features with a single PMV (Predicted Mean Vote) composite metric does not degrade detection performance by more than three percentage points. **Test:** PMV is computed per trial using the ISO 7730 / ASHRAE 55 formulation; the best H2a model (highest macro-averaged AUC) is trained twice, once on raw environmental features plus current and vibration and once on PMV plus current and vibration, with identical hyperparameters and thresholds. **Decision rule:** supported if |ΔTPR| ≤ 3 percentage points and the AUC difference is consistent with parity. If the airflow sensor fails validation, H3 and RQ3 are dropped and documented as a limitation, not reported as a negative result. <!-- Plain: A single "comfort score" can stand in for the raw environmental sensors without making the alarm worse. Conditional: only tested if the DIY airflow sensor is built and validated. -->

#### RQ4 — Generalization and confound verification

- **H4a:** Detection performance on held-out units remains within five percentage points of full-model performance, with no significant difference in paired outcomes. **Test:** leave-one-unit-out training over the healthy units; injected units are always held out and scored by every fold model. The generalization gap is computed for TPR and for AUC, and McNemar's test is applied to the paired binary trial outcomes. **Decision rule:** supported if the absolute TPR or AUC gap is at most five percentage points and McNemar's p > 0.05. Because injected units are always held out, this measures sensitivity to healthy-unit composition rather than generalization to a new injected unit; that limit is stated in the results. <!-- Plain: The model works on units it never saw during training. If performance drops more than five points on new units, it memorized unit identities instead of learning general operating patterns. -->

- **H4b:** Anomaly scores are not significantly correlated with time since last cleaning, ambient temperature, or ambient humidity, and do not differ significantly across sensor kits or locations. **Test:** Spearman's rank correlation for the three continuous confounds; one-way ANOVA for kit ID and location. **Decision rule:** supported if all tests have p > 0.05. If a confound is significant, it is added as a model feature, the model is retrained, and both the original and adjusted results are reported. <!-- Plain: The alarm is not just detecting "this unit is dirty," "it's a hot day," "this kit reads high," or "this building runs hot." If any of these track the score, the system is detecting a confound rather than a fault. -->

**Table 1.1. Hypothesis-to-Test Summary**

| Hypothesis | Unit of analysis | Test | Decision rule |
|---|---|---|---|
| H1a | Matched pre/post trial pairs, pooled across the two injected units | One-sided Wilcoxon signed-rank; Holm across 15 sensor-group × fault tests | Adjusted p < 0.05 and both units' median differences positive |
| H1b | Matched trial pairs per injected unit × fault type | One-sided exact Wilcoxon on δ; Holm across 3 faults per unit; 90% paired bootstrap | Adjusted p < 0.05 and bootstrap interval entirely above zero |
| H2a | Trial score per model | Paired one-sided Wilcoxon pre/post (Holm across 12); macro-averaged AUC with unit-clustered bootstrap; TPR/FPR at 5% and 15% FPR | Gate: Holm-adjusted p < 0.05 and TPR ≥ 80% at FPR ≤ 15%. Winner: highest macro-averaged AUC; ΔAUC interval excluding 0 required to separate models |
| H2b | Trial score per variant; unit-level median scores | 90% paired bootstrap on ΔAUC; leave-unit-out Spearman ρ; McNemar diagnostic | ΔAUC lower bound > −0.03 for every unit and ρ ≥ 0.90 |
| H3 | Trial score per variant | TPR and AUC comparison at matched thresholds | Absolute ΔTPR ≤ 3 pp and AUC consistent with parity |
| H4a | Leave-one-unit-out model scores | TPR/AUC gap; McNemar on paired outcomes | Gap ≤ 5 pp and McNemar p > 0.05 |
| H4b | Trial score joined with unit and visit metadata | Spearman ρ; one-way ANOVA | All p > 0.05 |

Note. H1a is the gate: if no sensor group separates pre from post, later experiments are still reported but interpreted as exploratory. H3 is conditional on a validated airflow sensor. The supervised classification experiment described in Chapter 3 is a secondary analysis, not a hypothesis, and is run only if fault injection yields at least 30 labeled samples.

---

## 1.2 Main Objective

Design and develop a non-invasive predictive maintenance framework for coiled evaporators in split-type air conditioning systems that detects anomalous operating behavior from external sensor data and supports triage between scheduled cleanings.

The framework comprises a sensor and data-acquisition layer, a healthy-baseline model, four unsupervised anomaly detection models compared under a common evaluation protocol, an optional PCA-reduced representation, and a conditional PMV-based representation. The output is an anomaly score per trial and a ranking of units, not a repair diagnosis.

## 1.3 Specific Objectives

1. Establish a data acquisition and preprocessing pipeline that records ambient, thermal, current, airflow, and vibration measurements at the trial level, extracts a fixed 20-feature window vector, and aggregates window scores into trial scores.

2. Determine which sensor groups discriminate pre-injection from post-injection operating behavior under controlled fault injection, using one-sided Wilcoxon signed-rank tests with Holm correction and a pre-specified sign-consistency rule.

3. Compare four unsupervised anomaly detection models (Isolation Forest, One-Class SVM, Gaussian Mixture Model, Autoencoder) on the same features and trial-level protocol, and select the model that best separates pre from post while meeting a true positive rate of at least 80% at a false positive rate of at most 15%.

4. Evaluate whether a PCA-reduced feature set is non-inferior to the full feature set for detection and preserves unit-level anomaly ranking, and whether a PMV composite can replace the raw environmental features without losing more than three percentage points of sensitivity.

5. Assess generalization across healthy units through leave-one-unit-out evaluation and verify that anomaly scores are not confounded by cleaning age, ambient conditions, sensor kit, or location.

## 1.4 Conceptual Framework

- **Independent variables:** ambient temperature and relative humidity; inlet, outlet, and coil temperatures and the supply–return differential; compressor and fan current; three-axis vibration; airflow velocity. Each maps to a fixed set of window features and to one of five sensor groups.
- **Mediating variable:** the anomaly detection model — a healthy-baseline z-score model for the sensor-group tests and a learned unsupervised model for the detection tests — which converts window-level features into a trial-level anomaly score.
- **Dependent variable:** the anomaly score and its derived decision metrics (TPR, FPR, AUC, unit-level ranking), which determine whether a unit is flagged for attention between scheduled cleanings.

Setpoint is recorded as metadata for pairing pre- and post-injection trials and is not a model feature. Unit identifier, visit identifier, kit identifier, and location are also metadata: they are used for grouping, unit-level splits, and confound checks, never as model inputs.

| Independent variable | Sensor | Data type | Model input |
|---|---|---|---|
| Ambient temperature, ambient relative humidity | BME280 | Continuous, 10 Hz | Ambient group (4 features) |
| Inlet, outlet, coil temperature | DS18B20 probes | Continuous, 10 Hz | Thermal group (8 features, including ΔT) |
| Compressor and fan current | Current sensor | Continuous, 10 Hz | Current group (3 features) |
| Vibration | MPU6050 | Three-axis acceleration, 100 Hz | Vibration group (3 features) |
| Airflow velocity | DIY airflow sensor (conditional) | Continuous, 10 Hz | Airflow group (2 features) |
| Thermostat setpoint | Manual reading | Metadata | Not a model input; pair matching only |

The framework's premise is that the model, not the individual sensor, is the mechanism that converts raw readings into a maintenance decision — but the model is only credible if the sensor groups it relies on are shown to respond to induced faults, which is why H1a precedes the model comparison.

## 1.5 Scope and Limitations

**Scope.** The study covers 30–40 healthy split-type air conditioning units across three sites (SBM AVR, the College of Engineering Building, and Faber Hall), each visited six times over a six-month rotation (five visits under the fallback schedule) with two portable sensor kits, plus one to two separate units reserved for controlled fault injection. Each healthy visit yields 10 trials of 60 seconds. Each injected unit is measured under three fault types (blocked return air, reduced refrigerant, misaligned fan) in three phases (pre, post, recovery) with 10 ideal or 8 fallback trials per phase. All sensors are external and non-invasive; the evaporator is never opened, accessed, or modified for measurement.

**Limitations.**

1. **No direct observation of the evaporator.** The system infers condition from external proxies. It cannot distinguish among faults with the same external signature, and it does not measure refrigerant charge, coil surface condition, or internal pressures directly.

2. **Only one to two injected units.** Controlled fault injection is performed on one to two units, not on the healthy sample. H1a therefore pools the two units' paired differences, which increases the number of paired trials but not the number of independent units. Significance applies to these two units; generalization across units is evaluated separately under H4a, and trials within a unit are repeated measures that are not fully independent.

3. **Visit cadence misses transients.** Six visits over six months capture slow degradation, not short-lived events such as a temporarily blocked filter or a cycling fault. A fault that appears and resolves between visits is invisible to the design.

4. **Portable kit variability.** Two kits rotate across sites, so mounting position, probe placement, and sensor aging differ between visits. The protocol fixes placement and records kit identity; H4b tests whether kit or location predicts the anomaly score, and a significant result triggers a retrained, adjusted model rather than a silent correction.

5. **Fault injection is an experimental analogue.** Blocked return air, reduced refrigerant, and fan misalignment approximate common field faults but are induced under controlled conditions and at controlled severity. They do not reproduce the full range of severity, combined faults, or long-term corrosion seen in service.

6. **Low-cost sensor accuracy.** The BME280, DS18B20, MPU6050, and current sensor have error margins and calibration offsets. Calibration factors are applied in firmware, but residual drift adds noise and raises both false alarms and missed detections.

7. **Conditional airflow channel.** H3 and RQ3 depend on a validated DIY airflow sensor. If that sensor fails validation, the hypothesis is dropped and documented rather than replaced with a substitute measurement.

8. **Dropped retrospective layer.** The original design included a retrospective comparison against maintenance logs. That layer was dropped because the logs did not provide a reliable known-fault label; the formal validation is controlled fault injection. Results therefore describe performance under induced faults, not under historical field failures.

Despite these limitations, the study provides a viable foundation for non-invasive predictive maintenance of coiled evaporators using readily available sensors and a pre-specified, reproducible analysis.

## 1.6 Definition of Terms

Key terms defined in this study include: Anomaly Detection, Anomaly Score, Artificial Intelligence, Autoencoder, Coiled Evaporator, Controlled Fault Injection, Delta T (Supply–Return Differential), False Positive Rate, Feature Extraction, Gaussian Mixture Model, Holm Correction, Isolation Forest, Internet of Things, Leave-One-Unit-Out Evaluation, Machine Learning, Median Trial Score, One-Class SVM, Overfitting, Paired Difference, PCA (Principal Component Analysis), PMV (Predicted Mean Vote), Predictive Maintenance, Principal Component, Setpoint, Split-Type Air Conditioning System, Trial, True Positive Rate, Unit, Visit, Wilcoxon Signed-Rank Test, Window, and z-Score.

---

## Open items

| Owner | Section | Item |
|---|---|---|
| JRP | 1.1 / front matter | Adviser re-approval of the revised title (Options A–C). |
| SFS | 1.1 | Quantify the RA 11285 rationale with an estimated annual energy waste figure. |
| SFS | 1.5 | Add the scope diagram (in scope vs. out of scope, non-invasive boundary). |
| All | 1.6 | Expand each term into a full definition; the list above is only the term inventory. |
