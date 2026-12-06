# Plan: change the draft to a one-kit basis

Roadmap item: "Fix the number of kits and visits" (Critical, 3.1.1 to 3.1.7). This plan covers the kit number only.

Checked against `Thesis II Proposal Draft.docx` as saved on 2026-12-05 at 01:44.

## Decision

One portable kit only (confirmed 2026-12-05). There is no kit comparison, kit-to-kit calibration or Kit ID confound check.

## Who does what

- **Researchers:** apply edits 1–7 to the SharePoint original. Do not edit the local copy.
- `AGENTS.md` already records the decision. No further edit is needed there.
- Do not create or edit anything in `documents/notes/`. Do not change firmware or code.

"Find" text is quoted from the draft. If any "Find" text no longer matches, flag it instead of improvising.

---

## Edit 1: Chapter 1, limitations

**Find:**

> using only one portable sensor kits

**Replace with:**

> using only one portable sensor kit

**Find:**

> This limitation will be mitigated through a standardized measurement protocol and kit ID tracking to improve consistency across data-collection sessions.

**Replace with:**

> This limitation will be mitigated through a standardized measurement protocol and a routine consistency check of the kit to improve consistency across data-collection sessions.

## Edit 2: 3.1.3, phased start

**Find:**

> Phased start; expand as the two-kit rotation stabilizes.

**Replace with:**

> Phased start; expand as the one-kit rotation stabilizes.

## Edit 3: 3.1.4, hardware introduction and node names

**Find:**

> The physical data collection is executed using two complete, independent portable kits. Each kit consists of a decentralized sensor network utilizing the ESP32 ecosystem, broken down into the following specific configurations:

**Replace with:**

> The physical data collection is executed using one portable kit. The kit consists of a decentralized sensor network utilizing the ESP32 ecosystem, broken down into the following specific configurations:

**Find:** "Thermal Node Kits: Each node is powered by"

**Replace with:** "Thermal Node: This node is powered by"

In the same paragraph, change "It integrates" only if the sentence no longer reads correctly.

**Find:** "Electrical and Vibration Node Kits: Also utilizing the ESP32-C3, these nodes monitor power and mechanical distress. They are equipped with"

**Replace with:** "Electrical and Vibration Node: Also utilizing the ESP32-C3, this node monitors current and mechanical distress. It is equipped with"

## Edit 4: 3.1.5, Table 3.5 (definitions)

**Delete** the row:

| Term | Definition |
|---|---|
| Kit | A portable sensor set (KIT-A or KIT-B). Kit identity is metadata, not a model feature. |

The definition of "Visit" ("One kit placement and recording session on one unit…") stays.

## Edit 5: 3.1.7, first paragraph

**Find:**

> as the two portable measurement kits are rotated weekly across the 30–40 targeted air conditioning units

**Replace with:**

> as the portable measurement kit is rotated weekly across the 31 targeted air conditioning units (minimum of 20 as fallback)

## Edit 6: 3.1.7, replace "Kit Calibration and Bias Mitigation"

**Replace the whole paragraph** starting "Kit Calibration and Bias Mitigation Prior to every daily deployment" **with:**

> **Kit Consistency Check** Before every day of deployment, the kit is placed in a uniform environment and one trial is recorded. The temperature readings of the sensors are compared with one another, and the current reading is checked with no load. The results are logged and compared with earlier checks. If a difference exceeds [TO CONFIRM: temperature limit in °C and current limit in A, based on the results of Section 3.1.9], the kit is inspected before any data are collected.

The researchers must fill in the "TO CONFIRM" limits.

## Edit 7: 3.1.7, delete the Kit ID paragraph

**Delete the whole paragraph** starting "To systematically monitor hardware-induced anomalies, the specific Kit ID".

---

## Done when

- The draft nowhere describes two kits, KIT-A or KIT-B, kit-to-kit calibration, or a Kit ID check.
- The consistency check has real limits in place of "TO CONFIRM".
- The table of contents is updated.

## Not covered (decide separately)

- Other "30–40 units" wording outside the 3.1.7 first paragraph, including Table 3.5 "Sampling frame".
- The ESP32-CAM entry in 3.1.7.
- The minimum number of visits.
