# Plan: SCT-013 calibration firmware, 2026-12-14

**File:** `codes/calibration/sct013_calibration/sct013_calibration.ino`
**Board and wiring:** current node, `experiment/current_node_schematic.svg` (CT on GPIO1, bias from 3V3).
**Reference:** Lutron CM-6156 clamp meter (the only meter available). Its datasheet accuracy on the 600 A range is +/-(1.5 % + 15 digits) at 0.1 A per digit, so the load wire is looped through the jaws (10 turns by default since 2026-12-15; the 2026-12-14 run used 20) and the reading is divided by the number of turns.

- Levels: `L0` no load (noise floor), `L1`-`L3` heating loads of about 2, 4 and 6 A. 30 readings each.
- Per reading the user types the CM-6156 display value; the node divides it by the turns (`t <n>`). The node value is the mean of the twenty 100 ms RMS windows (1 kHz, mean removed) in the 2 s before Enter.
- `z` records the 30 no-load readings by itself, 2 s apart. Loaded readings are also at least 2 s apart, to keep appliance on-time short. `d` runs the 30-minute drift check.
- `c`: fit `ref = a + b * raw` on `L1`-`L3`; pass = corrected error within +/-10 % of reference for at least 95 % of readings at each level, and SD of the raw reading at most 2 % of its mean. Noise floor = mean + 3 SD of `L0`.
- Readings are saved to flash; Wi-Fi radio on, as in field use. Readings that clip the ADC are not stored.
- Sampling is paced with `micros()` and the schedule restarts at every window. Draft 3.1.9.3 says hardware timer; reword the draft or change the deployment firmware later.

**Not decided / not done:** the draft still names a power meter and the old levels and limits. The coil test lead is mains wiring and must be built by a technician or electrician.

**Done when:** it compiles with ESP32 core 3.x. The final fit is repeated in R once data exists.
