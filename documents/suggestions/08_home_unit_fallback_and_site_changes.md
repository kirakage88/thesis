# Draft changes: home-unit fallback and two-site scope

Based on `Thesis II Proposal Draft.docx` as read on 2026-12-01. Paste into your working copy.

**[Brackets]** are facts you still need to fill in. Do not leave them in the document.

---

## 0. Confirm before pasting

1. Are all **31 units** split-type? How many are in SBM-AVR **[n_SBM]** and in the Engineering Building **[n_ENG]**?
2. Have they passed the baseline "Normal" screening? The text below treats 31 as *identified*, not yet *healthy*. Only units that pass can be used for training.
3. Has your adviser approved the new title and the home-unit fallback? The approval and certification pages carry the old title.

---

## 1. Title (cover page and both certification pages)

> Development of a Predictive Maintenance Framework Using Non-Invasive Anomaly Detection for Coiled Evaporators in Split-Type Air Conditioning Systems Installed in the College of Engineering Building and SBM-AVR Facilities of Xavier University – Ateneo de Cagayan

## 2. Chapter I, 1.4 Limitations

**Replace** the first sentence under *Non-Invasive Monitoring and Limited Fault Observability*:

> The study is limited to the use of non-invasive external sensors for monitoring split-type air-conditioning units at two sites, the SBM-AVR Facilities and the College of Engineering Building. A total of 31 units were identified during site inspection.

**Add** a new subsection:

> **Fault Injection on Residential Units**
> 
> Controlled fault injection is planned on separate test units on campus. If injection on campus units is not permitted or not feasible, it will be performed on residential split-type units. Residential units may differ from campus units in capacity, age, usage pattern, and room conditions. The detection results therefore apply only to the units injected and are not claimed for the campus population. The healthy-baseline model remains trained on campus units only.

## 3. Chapter III, 3.1.1 Research Design Overview

First sentence, **replace** "installed in the College of Engineering Building, Faber Hall, and the SBM-AVR" with:

> installed in the College of Engineering Building and the SBM-AVR Facilities

**Replace** "the hardware kit rotates weekly across 30–40 units (minimum of 20 units as fallback)" with:

> the hardware kits rotate weekly across the healthy monitoring units drawn from the 31 units identified during site inspection (minimum of 20 units as fallback)

**Add** after the sentence on "structurally injected faults":

> Fault injection is performed on units that are separate from the training set. Where campus units cannot be used for injection, residential split-type units serve as the test units (Section 3.1.3).

**Second paragraph** (and the same sentence under 3.1), replace "a targeted sample size of 30 to 40 split-type air conditioning units (minimum of 20 units as fallback) installed across the SBM AVR facilities, the College of Engineering, and Faber Hall" with:

> the healthy monitoring units drawn from the 31 split-type air conditioning units identified at the SBM-AVR Facilities and the College of Engineering Building (minimum of 20 units as fallback)

## 4. Table 3.2, `location` row

> | location | Collection site: SBM-AVR, College of Engineering, or Residential (injection fallback only) | Pair matching only; not a model feature |

## 5. Section 3.1.3 Sampling Areas

**Opening paragraph, replace:**

> Purposive sampling will be used to select the air conditioning units monitored in this study. The aim is not to draw a random sample of all campus units, but to assemble a monitoring set that is relevant to the fault-detection question: split-type units drawn from two sites with different operating loads and maintenance contexts, and accessible enough to support a six-month weekly rotation with two portable kits.

**Second paragraph, replace:**

> A site inspection identified 31 units across the two sites. Those that pass the baseline inspection will form the healthy (normal-condition) monitoring set. A separate set of 1–2 fault-injection units will be used for controlled validation and will not be counted among the healthy units. If the two-kit rotation cannot sustain all healthy units at the start, the study will begin with 20 and expand as the rotation stabilizes.

**Table 3.4:**

| Component                | Target                                       | Role                                                     |
| ------------------------ | -------------------------------------------- | -------------------------------------------------------- |
| Identified units         | 31                                           | Result of site inspection.                               |
| Healthy monitoring units | Up to 31 (those passing baseline inspection) | Training and baseline data.                              |
| Fault-injection units    | 1–2                                          | Separate pre/post validation; never used for training.   |
| Fallback                 | 20 healthy                                   | Phased start; expand as the two-kit rotation stabilizes. |
| Per-site allocation      | SBM-AVR: [n_SBM]; Engineering: [n_ENG]       | From site inspection; to be confirmed with the PPO.      |

**Per Location Breakdown:** change "three sites" to "two sites", change "The final number of units contributed by each site will be set after the site inspection, subject to the 30–40 total" to "The site inspection identified [n_SBM] units in SBM-AVR and [n_ENG] in the College of Engineering Building", **delete item 3 (Faber Hall)**, and delete the last sentence of item 1 ("The number of units contributed by this site will be set during the site inspection").

**Selection criterion 4, replace:**

> 4. PPO confirmation. The final list of campus units will be confirmed with the PPO.

**Closing paragraph, replace "The 30–40 healthy units form the monitoring sample" with** "The healthy units form the monitoring sample."

**Add** at the end of 3.1.3:

> **Fault-Injection Units and Residential Fallback**
> 
> Fault injection will be performed on campus test units if permission is granted. If it is not permitted or not feasible, residential split-type units will be used instead, subject to the following criteria:
> 
> 1. Split-type, with the same compressor control type (inverter or non-inverter) as most monitored campus units, and a cooling capacity within the range of those units.
> 2. In normal condition at the start, with no known unresolved fault.
> 3. Written consent from the owner, covering the procedures, possible risks to the unit and its warranty, restoration after testing, and the right to withdraw.
> 4. Preferably from two different households when two units are used.
> 5. Measured with the same kits, sensor placement, and trial protocol as the campus units.
> 
> Residential units are used only for testing. They are never used to fit the scaler, PCA, or models, or to set the anomaly threshold. The brand, capacity, compressor type, and approximate age of each unit will be recorded.

## 6. Section 3.1.5 Data Gathering Procedure

**Table 3.5, Sampling frame:**

> | Sampling frame | The healthy units (drawn from the 31 identified) and the 1–2 injected units selected in Section 3.1.3. |

**Table 3.7, Healthy units:**

> | Healthy units | Nh | 31 (ideal); 20 (fallback) | Purposive sample; Section 3.1.3. |

**Symbol list:** `Nh = number of healthy units (31 ideal; 20 fallback).`

**Data volume table:**

| Scenario | Nh  | Ni  | V   | Tp  | Healthy windows | Injection windows                 | Total windows | Total trials |
| -------- | --- | --- | --- | --- | --------------- | --------------------------------- | ------------- | ------------ |
| Ideal    | 31  | 2   | 6   | 10  | 11,160          | 1,080 | 12,240        | 2,040        |
| Fallback | 20  | 2   | 5   | 10  | 6,000           | 1,080                             | 7,080         | 1,180        |

**Paragraph under it:** change "2,280 total trials and 13,680 total windows" to "2,040 total trials and 12,240 total windows".

> These ideal figures assume all 31 units pass the baseline inspection. If fewer pass, healthy windows = Nh × 360 and healthy trials = Nh × 60.

**Add** after the threshold equation:

> The threshold is set from held-out campus units only. A residential test unit may score above it even when healthy, so the proportion of its pre-injection trials above the threshold is reported alongside the TPR.

## 7. Section 3.1.6 Statistical Analysis

**H1a**, add after the pooling explanation:

> When residential units are used, the two units may differ from each other. Each unit's median paired difference and direction are therefore reported, and the existing requirement that both be positive applies.

**H2a**, add to *Reporting*:

> Two false-positive rates are reported and named separately: the held-out campus FPR (healthy campus trials above the threshold) and the pre-injection FPR (pre-injection trials of the test unit above the threshold). A high pre-injection FPR indicates that the model does not transfer to that unit, and its TPR is then interpreted with caution.

Also **[decide which FPR the 15% gate uses]**. The text says held-out healthy; the equation uses pre-injection. Recommended: require both to be at or below 15%.

## 8. Section 3.1.7 Mounting Protocol

**Replace** "across the 30–40 targeted air conditioning units" with "across the monitored air conditioning units".

## 9. Section 3.1.8, Validation Layer 1

**Replace** "will be deliberately introduced on test units" with:

> will be deliberately introduced on test units that are separate from the training set. These are campus units where permitted, or residential units under the fallback described in Section 3.1.3

## 10. Section 3.1.11 Experimental Procedures (currently empty)

This covers only the fallback and safety steps, not the whole section.

> **Fault-Injection Procedure**
> 
> 1. Obtain permission: campus facilities approval for campus units, or written owner consent for residential units.
> 2. Inspect the unit and confirm it is in normal condition. Record brand, capacity, compressor type, and approximate age.
> 3. Mount the kit following Section 3.1.7.
> 4. For each fault type, record the pre-injection trials, introduce the fault, record the post-injection trials, restore the unit, and record the recovery trials.
> 5. Match setpoint and operating mode between pre and post trials, and record ambient conditions.
> 6. Refrigerant reduction and recharge are performed only by a licensed technician, with refrigerant recovered rather than vented. Fan-blade misalignment is performed with power isolated, by a qualified technician.
> 7. Stop the test and restore the unit if abnormal noise, overheating, icing, water leakage, or abnormal current is observed.
> 8. After the last fault, confirm with the owner or facilities staff that the unit operates normally.
> 
> If a fault type is not permitted on a unit, it is omitted for that unit, reported as such, and the Holm correction is applied to the number of tests actually run. This is decided before data collection on that unit.

---

## Not covered here (still open)

- H1a pools the two units, while the data-tables section says each injected unit is analyzed separately.
- H2b's objective and decision rule disagree.
- One kit vs. two kits.
- Remaining old content: 13 known-fault units, voltage, ESP32-CAM, "normal vs. degraded" research questions, "all 50 AC units" in 3.5.
- H3, H4a, H4b have no write-up in 3.1.6. H4b's location comparison should use the two campus sites only.
- `THESIS ROADMAP.md`, `AGENTS.md`, and `documents/draft/` still mention Faber Hall or the old unit counts.
