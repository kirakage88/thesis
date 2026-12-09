# Plan: correct the hardware section (3.1.4)

Roadmap item: "Correct the hardware section" (High, owner: Collin Asio). Remove barometric pressure, add the airflow sensor, and state the correct number of kits.

Checked against `Thesis II Proposal Draft.docx` as saved on 2026-12-07 at 10:56. None of the three fixes had been made.

## Who does what

- **Researchers:** apply the edits to the SharePoint original. Do not edit the local copy.
- Do not create or edit anything in `documents/notes/`. Do not change firmware or code.
- "Find" text is quoted from the draft. If it no longer matches, flag it instead of improvising.

## Confirm first

| # | Question | Used in |
|---|---|---|
| 1 | Which node carries the SCT-013? The vibration node now carries only the MPU6050. | Edits 3, 5 |
| 2 | Answered 2026-12-07: ZTS-3000-FSJT-V05. | Edits 4, 5 |
| 3 | How many receivers does the kit have? | Edit 6 |

## Edit 1: number of kits

Same as Edit 3 (first part) of `2026-12-05_one_kit_changes.md`. Apply it once.

**Find:**

> The physical data collection is executed using two complete, independent portable kits. Each kit consists of

**Replace with:**

> The physical data collection is executed using one portable kit. The kit consists of

## Edit 2: thermal node

**Find:** "Thermal Node Kits: Each node is powered by"

**Replace with:** "Thermal Node: This node is powered by"

## Edit 3: split the electrical and vibration node

**Find:** the whole paragraph starting "Electrical and Vibration Node Kits:".

**Replace with:**

> Vibration Node: An ESP32-C3 microcontroller with only an MPU6050 accelerometer, placed on or beside the indoor unit to capture abnormal blower and mechanical vibration.
>
> Current Sensing: An SCT-013 Split Core Current Transformer (30A/1V), connected to [TO CONFIRM: node]. Voltage is not measured.

## Edit 4: add the airflow node

**Insert** after the paragraphs from Edit 3:

> Airflow Node: A separate ESP32-C3 microcontroller with a ready-made ZTS-3000-FSJT-V05 wind speed sensor, placed 3 m straight out from the louver. It is separate from the vibration node because the two placements differ.

## Edit 5: component lists

**Find:** "Ambient Temperature, Humidity, and Pressure: BME280"

**Replace with:** "Ambient Temperature and Relative Humidity: BME280"

**Replace** the "Electrical and Vibration Node" list (heading and its three lines) with:

> **Vibration Node**
> Microcontroller: ESP32-C3
> Vibration Profiling: MPU6050 accelerometer
>
> **Airflow Node**
> Microcontroller: ESP32-C3
> Airflow: ZTS-3000-FSJT-V05

Add the line "System Current Input: SCT-013 Split Core Current Transformer (30A/1V)" under the node chosen in question 1. If it is its own node, give it its own list.

## Edit 6: communication and sampling rates

**Find:** "(10 Hz for BME280, DS18B20, and SCT-013; 100 Hz for the MPU6050)"

**Replace with:** "(10 Hz for the BME280, DS18B20, SCT-013, and airflow sensor; 100 Hz for the MPU6050)"

If the kit has one receiver, also change "Master Receivers: Dedicated ESP32 modules serve as central data aggregators. They receive" to "Master Receiver: A dedicated ESP32 module serves as the central data aggregator. It receives", and "designated master receivers collect" to "the master receiver collects".

## Done when

- 3.1.4 describes one kit.
- 3.1.4 does not mention pressure.
- The airflow sensor appears in the node descriptions, the component lists, and the sampling rates.
- The MPU6050 is alone on its node, and the SCT-013 is assigned to a node.
- No "TO CONFIRM" remains.

## Not covered

- Other two-kit wording (Chapter 1, 3.1.3, 3.1.5, 3.1.7): `2026-12-05_one_kit_changes.md`.
- 3.1.7: airflow sensor placement, MPU6050 placement (it still says inside the chassis beside the blower motor), and the ESP32-CAM entry.
- Pressure in the sensor code listings near the end of the draft.
