# Plan: fixed thermostat and fan settings, with the related limitation

Checked against `Thesis II Proposal Draft.docx` as saved on 2026-12-05 at 01:44. That copy standardizes the fan setting only "within a unit" for room air speed; no study-wide thermostat or fan setting was found.

## Decisions

1. All healthy and injected units are recorded with the same thermostat setpoint, mode and fan setting.
2. Maximum fan speed (confirmed by the researchers, 2026-12-05).
3. Thermostat setpoint of 20 °C (chosen by the researchers, 2026-12-05).
4. Warm-up time of 5 minutes (chosen by the researchers, 2026-12-07; check in the pilot).
5. The study states as a limitation that only one operating setting is covered.

## Who does what

- **Researchers:** fill in every "TO CONFIRM" item, then apply edit 2 to the SharePoint original. Edit 1 is replaced by `2026-12-05_limitations_rewrite.md`. Do not edit the local copy.
- Do not create or edit anything in `documents/notes/`. Do not change firmware or code.

---

## Edit 1: Chapter 1, new limitation

**Insert after** the paragraph under "Limited Monitoring Frequency and Sensor Placement Variability" (it begins "Data collection is conducted through weekly visits") and **before** the heading "Fault Injection on Residential Units":

> **Fixed Operating Settings**
>
> All units are recorded in cooling mode with the same thermostat setpoint of 20 °C and the maximum fan speed. The only exception is the post-injection trials of the reduced fan speed fault, which are recorded at the lowest fan speed. This reduces variation caused by user settings, but it does not make room temperature or humidity equal across units, which still depend on weather, time of day, room size, occupancy and unit capacity. The maximum fan speed also differs between unit models. The models therefore learn normal behavior only under these settings, and the results do not apply to other setpoints or fan speeds. A unit operated differently may be flagged even when healthy. Future work should include several temperature and fan settings.

## Edit 2: 3.1.5, new subsection "Operating Settings"

**Insert before** the heading "Room Air Speed Measurement":

> **Operating Settings**
>
> Before recording, each unit is set to cooling mode, a thermostat setpoint of 20 °C and the maximum fan speed. The louver is held in a fixed position with swing turned off. Doors and windows are closed. The unit runs for at least 5 minutes under these settings before the first trial. The same settings are used for healthy units and for the pre-injection, post-injection and recovery trials of injected units. The only exception is the post-injection trials of the reduced fan speed fault, which are recorded at the lowest fan speed. The setpoint is recorded as metadata, and any setting that cannot be applied is noted in the visit record.

---

## Done when

- Edit 2 and the "Fixed Operating Settings" limitation from the limitations rewrite plan are in the SharePoint draft with no "TO CONFIRM" left.
- The table of contents is updated.

## Not covered (decide separately)

- Whether 5 minutes of warm-up is enough; check this in the pilot. Both inverter and non-inverter units are included (changed 2026-12-07), so check the warm-up on both types.
- Permission to change settings in occupied rooms.
- Whether the experimental procedures section (3.1.11) should repeat these settings.
