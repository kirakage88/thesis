# Plan: Fault injection F1 to F3

Date: 2026-12-07. The researchers chose F1 to F3 "for now". Adviser and technician agreement is still needed. Items in [brackets] are not decided.

**Related:** draft text in `2026-12-07_experimental_procedure_3_1_10.md`; illustration in `experiment/fault_injection_3d.html`.

## Faults

| | F1 | F2 | F3 |
|---|---|---|---|
| Fault | Blocked return air | Reduced fan speed | Loose front panel |
| Label (`fault_type`) | `blocked_return_air` | `reduced_fan_speed` | `loose_front_panel` |
| Component | Return air filter | Blower wheel and fan motor | Front panel and latches |
| Represents | Clogged filter | Weakening fan (simulated) | Loose part (simulated) |
| Severity | [50 % of filter area] | [Lowest speed setting] | [Which latches, gap in mm] |
| Materials | Thin sheet cut to size, tape, ruler | Remote control | Ruler |
| Power | Off to apply and remove | On | Off to apply and remove |

## Apply and remove

**F1.** Apply: switch off, open the front panel, fix the sheet over the marked part of the filter, photograph it, close the panel, switch on. Remove: switch off, take out the sheet, close the panel, switch on.

**F2.** Apply: change the fan from maximum to the lowest speed with the remote and photograph the display. Remove: set the fan back to maximum.

**F3.** Apply: switch off, release the chosen latches, measure the gap, confirm the panel cannot fall, photograph it, switch on. Remove: switch off, close all latches, switch on.

Use the same severity, position and method on both injection units.

## Pilot run (before any counted data)

| Check | Pass condition |
|---|---|
| F1: coil icing over the whole fault period | No ice, no leak; otherwise reduce the covered area |
| F2: lowest speed | Unit runs steadily; no ice |
| F3: panel | Cannot fall; raw vibration signal differs from normal |
| Stabilization | Current and coil temperature level off within 5 minutes |
| Recovery | Readings return near the pre-fault level |
| Session length | Timed for one full fault cycle |

Pilot data are not analyzed or used for training. Judge F3 from the raw signal, not anomaly scores. If F3 shows nothing, decide on a replacement before data collection.

## Estimated session length

About 80 minutes per fault and about 4 hours per unit for three faults, plus setup. This assumes room air speed is measured (about 9 minutes per phase). Confirm in the pilot.

## Done when

Severity values are fixed, the pilot passes, and the adviser and technician have agreed.
