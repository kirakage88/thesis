# Plan: rewrite 1.5 Limitations of the Study into six limitations

Roadmap item: "Rewrite the old limitations" (High, owner Simon Sulibio).

Checked against `Thesis II Proposal Draft.docx` as saved on 2026-12-05 at 01:44.

## Decisions

1. Section 1.5 is reduced to six limitations.
2. The cloth-or-mesh, two-to-three-week and supervised classification text is removed.
3. Limitations that belong to one test (H2b, H3, H4) stay in 3.1.6.
4. This plan **replaces** edit 1 of `2026-12-05_one_kit_changes.md` and edit 1 of `2026-12-05_fixed_operating_settings.md`. Skip those two edits; the other edits in both plans still apply.

5. The class-imbalance and monitoring-frequency changes formerly in edits 9 and 10 of `2026-12-06_chapter1_research_gap_rewrite.md` are folded into the text below (moved 2026-12-07). The PPO figures come from `ACU RECORDS.xlsx` (see `documents/handoff/2026-12-06_acu_records_analysis.md`).

## Who does what

- **Researchers:** check the citations, then apply the edit to the SharePoint original. Do not edit the local copy.
- Do not create or edit anything in `documents/notes/`. Do not change firmware or code.

---

## Edit 1: 1.5 Limitations of the Study (replace the whole section)

**Replace everything** under the heading "1.5 LIMITATIONS OF THE STUDY", from the paragraph beginning "The researchers recognize that this study possesses multiple limitations" up to the heading "1.6 DEFINITION OF TERMS", **with:**

> The researchers recognize that this study has limitations that should be considered when interpreting its results. They arise from the non-invasive design and from the available time and resources.
>
> **Non-Invasive Monitoring and Scarce Fault Data**
>
> The study uses non-invasive external sensors to monitor split-type air-conditioning units at two sites, the SBM-AVR Facilities and the College of Engineering Building, where 31 units were identified during site inspection. Because the system does not access the evaporator interior, it cannot directly observe conditions such as refrigerant leaks or ice build-up. Documented faults are also scarce: the Physical Plant Office records list about 1,231 units and repair work orders for 105 of them from September 2024 to November 2026, but hold no operating measurements from before or during those faults, so labeled fault data cannot be assembled for training. The study therefore uses unsupervised anomaly detection trained on units considered normal. A detected anomaly does not identify a specific physical fault and requires further inspection. Because units are judged normal from non-invasive inspection and maintenance records, some may have undetected problems.
>
> **Monitoring Period, Frequency, and Sensor Placement**
>
> Data are collected through weekly visits with one portable sensor kit rotated across the units, so each unit is observed only a limited number of times within the six-month monitoring period. Gradual conditions such as coil fouling cannot be followed continuously, and short-term faults between visits may be missed. Fault injection tests whether faults can be detected under controlled conditions; it does not show early detection of naturally developing degradation between visits. Repeatedly installing and removing the kit may also introduce variation from differences in sensor position. A standardized mounting protocol and a routine consistency check of the kit are used to reduce this variation. Future studies should use longer and continuous monitoring.
>
> **Low-Cost Sensors and Setup Constraints**
>
> Budget constraints require low-cost sensors and a simple portable setup. Sensor noise and error may increase false alarms or missed faults (Tejani, 2024). Calibration reduces systematic error in the channels for which a reference instrument is available but does not remove noise. The accelerometer receives an offset correction only, so vibration features are treated as relative indicators. Cost and integration effort also limit the complexity of the system (Banetti, 2023). Future work may use higher-grade sensors and a more integrated installation.
>
> **Fixed Operating Settings**
>
> All units are recorded in cooling mode with the same thermostat setpoint of 20 °C and the maximum fan speed. The only exception is the post-injection trials of the reduced fan speed fault, which are recorded at the lowest fan speed. This reduces variation caused by user settings, but it does not make room temperature or humidity equal across units, and the maximum fan speed differs between unit models. The models therefore learn normal behavior only under these settings, and the results do not apply to other setpoints or fan speeds. A unit operated differently may be flagged even when healthy. Future work should include several temperature and fan settings.
>
> **Limited Controlled Fault Injection**
>
> Fault detection is evaluated with three induced faults on one or two separate test units. Induced faults may not reproduce how faults develop naturally. Reduced fan speed is simulated with the control setting and a loose front panel stands for a loose part, so neither reproduces the wear of an actual failed component. Injection is planned on campus units; if this is not permitted or not feasible, it will be performed on residential split-type units, which may differ from campus units in capacity, age, usage pattern, and room conditions. The detection results therefore apply only to the units and faults tested and are not claimed for the campus population. The healthy baseline model is trained on campus units only.
>
> **Scope Limited to Framework Development**
>
> The study is limited to the development and evaluation of a predictive maintenance framework based on non-invasive anomaly detection. It does not include a benefit-cost analysis or any other economic analysis, such as estimates of energy savings, repair cost avoidance, return on investment, or payback period. It also does not examine how the framework would work with the existing scheduled maintenance program, including changes to maintenance schedules, work-order procedures, staffing, or decision-making within the PPO. Although the framework is intended to support maintenance staff in identifying units that may need inspection, its operational, financial, and organizational effects are not measured and are recommended for future study.

Afterwards, update the table of contents.

---

## Done when

- Section 1.5 has the six limitations above and no mention of cloth or mesh, two to three weeks, supervised classification, 30 to 40 units, or Kit ID.
- Section 1.5 has no "2,599", "13 known-fault", or "0 to 3" figures.
- The Tejani (2024) and Banetti (2023) citations have been checked against the sources and still support the sentences they follow.
- Banetti (2023) and Niknami et al. (2024) have entries in the reference list. Neither name was found there in the 01:44 copy. Niknami et al. (2024) is also cited in Chapter 1 outside 1.5, so it is still needed after this edit. If a Banetti (2023) source cannot be found, drop that citation.

## Not covered (decide separately)

- The conceptual framework text before 1.5 still mentions voltage and set temperature as an independent variable.
- Whether the consistency check in the second limitation is adopted (see the one-kit plan, edit 6). If not, remove that mention.
- The 5-minute warm-up is to be checked in the pilot. The 20 °C setpoint and maximum fan speed were confirmed on 2026-12-05.
