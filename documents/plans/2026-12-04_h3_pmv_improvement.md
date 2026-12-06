# Plan: write H3 (PMV) as an AUC improvement test

Roadmap item: "Complete the statistical analysis" (Critical, owner John Pacaldo, section 3.1.6). This plan covers H3 only; H4a and H4b are separate.

Checked against `Thesis II Proposal Draft.docx` as saved on 2026-12-04 at 23:08. Only Section 3.1 is changed.

## Decisions

1. H3 tests whether PMV **improves** detection.
2. PMV uses a separately measured **room air speed**, not the airflow sensor, with fallbacks (see below).
3. One PMV value per window replaces the 4 ambient features only, giving 17 features. The 2 airflow features are kept.
4. It uses the H2a model with the highest pooled AUC.
5. The measure is AUC(PMV) − AUC(raw) with a 95% paired bootstrap interval. It is supported only if the whole interval is above 0.
6. TPR and FPR are reported but do not decide the hypothesis.
7. H3 no longer depends on the airflow sensor. If that sensor fails validation, H3 compares 18 raw features with 15.

## Room air speed method (one method for the whole study)

| Priority | Method | Use it when |
|---|---|---|
| 1 | Low-speed thermal (hot-wire) anemometer | One can be borrowed or bought |
| 2 | Laboratory rotating vane anemometer | Option 1 is unavailable, and the vane's stated range starts at 0.2 m/s or lower and it gives steady readings at every measurement point in a trial room |
| 3 | Constant 0.1 m/s | Neither instrument is suitable |

Choose the method before data collection starts and use it for every healthy and injected session. Do not mix methods.

## Candidate instruments (web search, 2026-12-04; verify on datasheets)

| Instrument | Finding | Assessment |
|---|---|---|
| [Testo 405i](https://www.testo.com/en-US/testo-405i/p/0560-1405) hot-wire probe | 0 to 30 m/s; ±(0.1 m/s + 5% of reading) from 0 to 2 m/s; 0.01 m/s resolution. One UK listing: [£120.19](https://uk.rs-online.com/web/p/anemometers/9132575) | Best candidate found, but its error near 0.1 m/s is about as large as the reading |
| [Renesas FS3000](https://www.renesas.com/us/en/products/sensor-products/flow-sensors/fs3000-air-velocity-sensor-module) module | 0 to 7.23 m/s (1005 version); 5% of full scale, about ±0.36 m/s | Not suitable for room air |
| [Modern Device Wind Sensor Rev. P](https://moderndevice.com/product/wind-sensor-rev-p) | Analog hot wire; needs 10–12 V; no indoor accuracy figure found | Not recommended without its own calibration |

Local availability and prices were not checked. Ask the university laboratories first.

## Proposed constants (researchers and adviser to confirm)

Metabolic rate 1.1 met, clothing insulation 0.7 clo (seated faculty-room occupants in uniforms or T-shirts, some with jackets; chair insulation not added), mean radiant temperature equal to air temperature, external work 0, fallback air speed 0.1 m/s. Add a citation (ISO 7730 or ASHRAE 55) for the metabolic and clothing values. Fix them all before any injected results are examined.

## Who does what

- **Researchers:** get the adviser's agreement, choose the air speed method, apply edits 1–6 to the SharePoint original, and add ISO 7730 (with the edition year consulted) to the references. Do not edit the local copy.
- `AGENTS.md` (edit 7) has been applied.
- Do not create or edit anything in `documents/notes/`. Do not change firmware or code.

Equations are written in LaTeX (`$$` for display, `$` for inline); enter them with Word's equation editor. If any "Find" text no longer matches, flag it instead of improvising. In edits 1 and 3, keep the wording for the chosen method and delete the other options once the choice is made.

---

## Edit 1: 3.1.5, new subsection "Room Air Speed Measurement"

**Insert at the end of 3.1.5**, after the caption "Table 3.9 Format of Each Data Object" and before the heading "3.1.6":

> **Room Air Speed Measurement**
>
> Room air speed is needed only for the PMV feature in Hypothesis 3. It is measured separately from the airflow sensor of the kit, which monitors the air conditioning unit. A low-speed thermal anemometer is used. If none is available, a rotating vane anemometer from the laboratory is used, provided its measuring range starts at 0.2 m/s or lower and it gives steady readings at every measurement point in a trial room. If neither instrument is suitable, room air speed is not measured and a constant of 0.1 m/s is used. One method is chosen before data collection and used for all sessions.
>
> When measured, readings are taken at a fixed seated occupant position at heights of 0.1 m, 0.6 m and 1.1 m above the floor, for 3 minutes at each height, with the unit running. The average of the three heights is the room air speed of the session. It is measured before the trials of every healthy visit, and separately before the pre-injection, post-injection and recovery trials of each fault. The position, fan setting, louver setting, and door and window states are recorded and kept the same within a unit. A reading below the instrument's measuring range is not recorded as zero; 0.1 m/s is used and the reading is flagged.

## Edit 2: 3.1.4, Table 3.2 (metadata columns), two new rows

**Insert after** the `setpoint_meta` row:

| Column | Description | Role |
|---|---|---|
| room_air_speed | Average room air speed of the session in m/s | Used only to compute the H3 PMV feature |
| room_air_speed_method | thermal, vane, constant, or flagged below range | Traceability |

Then update the metadata column count in Table 3.9. Before editing it, check it: Table 3.9 shows 12 columns, but the text of Table 3.2 appears to list 11.

## Edit 3: 3.1.6, new Hypothesis 3 section

**Insert after** the H2b paragraph ending "…the comparison has little ability to distinguish them." and **before** the heading "3.1.7 STANDARDIZE PORTABLE KIT MOUNTING PROTOCOL":

> **Hypothesis 3**
>
> **Hypothesis:** Replacing the raw ambient features with a single Predicted Mean Vote (PMV) feature improves anomaly detection.
>
> **PMV feature:** One Predicted Mean Vote (PMV) value is computed for each 10-second window using the method of ISO 7730. The air temperature and relative humidity are the window means of the calibrated ambient readings. The air speed is the room air speed of the session (Section 3.1.5), or 0.1 m/s if it is not measured. The remaining inputs are held constant: mean radiant temperature equal to air temperature, metabolic rate of 1.1 met, external work of zero, and clothing insulation of 0.7 clo. These represent seated occupants of a faculty room wearing uniforms or T-shirts, some with jackets; the insulation of the chair is not added. The calculation is performed in Python using an implementation of ISO 7730, and the software name and version are recorded.
>
> **Trial scores used:** Two sets of trial scores from the H2a model with the highest pooled AUC. The raw version uses the full 20 features. The PMV version replaces the four ambient features with the PMV feature, leaving 17 features: 8 thermal, 3 current, 3 vibration, 2 airflow and 1 PMV. If the airflow sensor fails validation, the two airflow features are removed from both versions, giving 18 and 15 features. Both versions use the same model settings; only the input differs. Both are fitted on healthy units only, with standardization applied as for the other features. Injected trials are scored by the final models fitted on all healthy units.
>
> **Test:** The AUC of each version is computed as in Hypothesis 2A, using the pre-injection and post-injection trials of both injected units and all three fault types. The difference is
>
> $$
> \Delta \mathrm{AUC} = \mathrm{AUC}_{\mathrm{PMV}} - \mathrm{AUC}_{\mathrm{raw}}
> $$
>
> A positive value means the PMV version separates pre-injection and post-injection trials better. Its uncertainty is estimated with the paired bootstrap described in Hypothesis 2B (pairs resampled within each injected unit and fault type, 2,000 repetitions, recorded random seed, models not refitted). The 2.5th and 97.5th percentiles of the resampled differences form the 95% interval $[L, U]$.
>
> **Decision Rule:** H3 is supported if $L > 0$. If $U < 0$, it is not supported and the PMV version is reported as performing worse. Otherwise it is not supported, and no clear difference between the versions is reported.
>
> **Reporting:** Report both AUC values, $\Delta \mathrm{AUC}$ and its 95% interval, the air speed method, and the measured room air speeds. For each version, also report TPR and measured FPR at the 95th and 85th percentile thresholds, obtained with the procedure in Section 3.1.5 using that version's own scores. These values are descriptive and do not decide the hypothesis. Report the range of PMV values and the proportion of windows whose inputs or PMV fall outside the applicability limits of ISO 7730; these windows are kept and not truncated. As sensitivity checks, recompute the PMV feature with clothing insulation of 0.5 clo and 1.0 clo and, if air speed was measured, with a constant 0.1 m/s; refit the PMV version for each and report the change in PMV values, AUC and $\Delta \mathrm{AUC}$. The decision rule uses the main settings only.
>
> **Limitations:** Mean radiant temperature, metabolic rate and clothing insulation are assumed, not measured. Room air speed is a single session average, so it does not change between windows or trials of a session, and an error in one measurement affects every trial of that session, including all trials of one injection phase. Anemometer error can be large relative to low room air speeds. If the constant is used, PMV varies only with air temperature and humidity. PMV was developed to predict human thermal comfort, not equipment condition, so it is used here only as a composite feature. Room conditions may fall outside the range for which ISO 7730 is intended. The model is chosen using the AUC of the raw version on the same injected trials, which may favor the raw version. If the raw version already separates the faults almost perfectly, there is little room for improvement. The interval reflects variation among trials from the injected units only.

## Edit 4: 3.1.6, Table 3.10 (trial scores), new row

**Insert a row** between "H2b PCA score" and "H4a/H4b aggregate":

| Score | Window-level basis | Trial aggregation | Primary use |
|---|---|---|---|
| H3 PMV score | Model output with PMV replacing the ambient features. | Median of six. | AUC improvement |

## Edit 5: 3.1.6, introduction

**Find:**

> the conditional H3,

**Replace with:**

> H3,

## Edit 6: 3.1.9, airflow validation (two sentences)

**Find:**

> This channel is conditional: the procedure is executed only if the sensor is built, and the hypotheses that depend on it (H3 and RQ3) are dropped and documented as a limitation if it fails validation.

**Replace with:**

> This channel is conditional: the procedure is executed only if the sensor is built. If it fails validation, the airflow features are removed and this is documented as a limitation. Hypothesis 3 does not depend on this sensor because it uses a separate room air speed.

**Find:**

> Because the channel is conditional, a failed validation is reported as a limitation and the dependent hypotheses are dropped rather than replaced with a substitute measurement.

**Replace with:**

> Because the channel is conditional, a failed validation is reported as a limitation and the airflow results are dropped rather than replaced with a substitute measurement.

## Edit 7: `AGENTS.md` (applied)

Updated the Architecture line, added the H3 rule after the H2b rule, and adjusted the H4 rule.

---

## Done when

- The adviser has agreed to keep H3 in this form.
- The air speed method is chosen, and edits 1 and 3 describe only that method (plus the 0.1 m/s rule for below-range readings if an instrument is used).
- Edits 1–6 are in the SharePoint draft.
- The constants are confirmed and cited, and ISO 7730 is in the references. The PMV equations are not written out in the draft.

## Not covered (decide separately)

- Which ISO 7730 implementation is used (`pythermalcomfort` is one option). It must not blank out windows outside the standard's limits, and its output should be checked against example values from the standard.
- Checking or calibrating the room anemometer.
- Whether typical occupant clothing is noted at each visit, and whether the faculty-room constants suit other room types such as classrooms and laboratories.
- Where the airflow sensor is mounted (3.1.7).
- Whether H1 and H2 use 18 features if the airflow sensor fails.
- Chapter 1: the objective says PMV "changes" sensitivity while the research question says "improve", and any wording that makes H3 depend on the airflow sensor.
- What H3 does if only one injected unit is available.
