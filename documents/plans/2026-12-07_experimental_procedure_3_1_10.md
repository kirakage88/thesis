# Plan: Section 3.1.10 Experimental Procedure

Date: 2026-12-07. Status: draft text for the researchers to edit. Items in [brackets] are not yet decided. The researchers chose faults F1 to F3 for now; adviser and technician agreement is still needed. Fault details: `2026-12-07_fault_injection_F1_F3.md`.

**File to change:** `Thesis II Proposal Draft.docx`, section 3.1.10, applied by the researchers.

---

## 3.1.10 Experimental Procedure

This section gives the steps that will be followed during data collection. Sampling is described in Section 3.1.3, sampling rates and room air speed in Section 3.1.5, and sensor mounting in Section 3.1.7. Both inverter and non-inverter split-type units will be included.

### 3.1.10.1 Materials and Common Preparation

The materials are the Ambient, Current, Vibration and Airflow nodes, one receiver, a laptop, the room air speed instrument and a log sheet. The Vibration node will be placed on the right side of the indoor unit as seen when facing it. The Airflow node will be placed 3 m from the louver, directly in line with the discharge air.

All trials will be recorded in cooling mode, with a thermostat setpoint of 20 °C, maximum fan speed, the louver in a fixed position with swing off, and doors and windows closed. The only exception is the fan speed during the reduced fan speed fault.

A trial will be repeated if data are missing, a sensor reports an error, the compressor stops, a door or window is opened, or a node is moved.

### 3.1.10.2 Safety Precautions

1. A technician will supervise all fault-injection sessions.
2. The unit will be switched off at the breaker before the indoor unit is opened, before the current transformer is clamped or removed, and before the blocked return air or loose front panel fault is applied or removed.
3. No mains wiring will be cut or stripped. The current transformer will clamp only an insulated conductor.
4. A stable ladder will be used, with a second person holding it.
5. Nothing will be inserted into the indoor unit while it is running.
6. Sensors and cables will be kept clear of the fan, the louver and condensate water.
7. The session will stop if there is a burning smell, unusual noise, water leakage or ice on the coil.

### 3.1.10.3 Healthy Unit Procedure

1. The unit will be confirmed to meet the normal-condition criteria.
2. The four sensor nodes will be mounted.
3. Each node will be checked for detection and plausible readings.
4. The operating condition will be set and the unit run for 5 minutes.
5. The room air speed will be measured.
6. Ten trials of 60 s each will be recorded.
7. The files will be checked for completeness and any invalid trial repeated.
8. The nodes will be removed and the log sheet completed.

### 3.1.10.4 Fault-Injection Procedure

1. Steps 1 to 4 of the healthy unit procedure will be performed on the injection unit.
2. The room air speed will be measured and 10 pre-injection trials recorded.
3. The fault will be applied.
4. The unit will run for 5 minutes, then a 60-s check trial will be recorded to confirm that all channels are recording. The check trial will not be analyzed.
5. The room air speed will be measured and 10 post-injection trials recorded.
6. The fault will be removed.
7. The unit will run for 5 minutes, then a 60-s check trial will be recorded. The researchers will confirm that the fault has been removed and that the unit shows no abnormal noise, leakage or ice.
8. The room air speed will be measured and 10 recovery trials recorded.
9. Steps 2 to 8 will be repeated for the next fault.

The faults will be applied one at a time, in the order F1, F2, F3. Pre-injection trial 1 will be paired with post-injection trial 1, and so on up to trial 10. If the unit does not return to normal after a fault is removed, the session will stop.

### 3.1.10.5 Injected Faults

Three faults will be applied on units that are not used for training.

| Fault | How applied | Severity | How removed |
|---|---|---|---|
| F1: Blocked return air | With power off, a thin sheet will be fixed over part of the return air filter | [50 % of filter area] | With power off, the sheet will be removed |
| F2: Reduced fan speed | The fan will be changed from maximum to the lowest speed | [Lowest setting] | The fan will be returned to maximum |
| F3: Loose front panel | With power off, the front panel latches will be released so that the panel stays attached but is not seated | [Which latches, gap in mm] | With power off, all latches will be closed |

F2 and F3 are simulations: F2 stands for a weakening fan and is made with the control setting, and F3 stands for a loose part. They do not reproduce the wear of an actual failed component. F2 is the only condition recorded at a fan speed other than maximum.

---

## Changes needed elsewhere in the draft

- Replace "reduced refrigerant" and "misaligned fan" wherever they appear (Table 3.2 `fault_type`, 3.1.3, 3.1.5, 3.1.8, H1b, Chapter 1). Labels: `reduced_fan_speed`, `loose_front_panel`.
- Remove claims about faults in the cooling circuit; none of the three faults tests it.
- Add the F2 and F3 simulation limitation to Chapter 1.
- State in 3.1.3 that both inverter and non-inverter units are included, and keep the compressor control type wording in the residential criteria.
- Change the airflow distance to 3 m wherever 5 m appears, including `2026-12-07_hardware_section_3_1_4.md`.
- 3.1.7: update the MPU6050 and airflow placement. Check that the right-side mounting matches the orientation in the offset procedure.

## Open items

- Adviser and technician agreement on the faults and severity.
- The pilot run in the fault plan.
- Permission to change settings in occupied rooms.
- Pilot check that 5 minutes is enough for current and coil temperature to level off.

## Done when

Section 3.1.10 is in the draft with no [brackets] left.
