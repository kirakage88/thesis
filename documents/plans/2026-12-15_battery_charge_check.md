# Battery charge check (2026-12-15)

Goal: charge the 18650 cells of the battery-powered nodes (vibration, airflow, ambient/current if battery fed) and know when they are full before the ESP-NOW tests (2026-12-16).

## Files
- `codes/calibration/battery_check/battery_check.ino` (new): reads battery voltage, prints % and a READY/CHARGE verdict.
- `experiment/battery_charge_schematic.svg` (new): TP4056 + 18650 + 100 k / 100 k divider to GPIO4, optional CHRG/STDBY taps.

## Design
- Divider B+ -> 100 k -> GPIO4 -> 100 k -> GND, 100 nF from GPIO4 to GND. GPIO4 is ADC1 (safe with the Wi-Fi/ESP-NOW radio on). It is free on the vibration node (SDA 8, SCL 9) and the airflow node (signal 3); check the ambient node's pins before wiring it there.
- Tap the divider on the battery side (B+), before the DPDT switch, so the cell is readable with the node off. Drain about 21 uA.
- Voltage to percent: single-cell Li-ion lookup table, linear interpolation. Valid only at rest; while charging the voltage reads high, so "FULL" needs the charger unplugged and a short rest.
- Verdict: `READY` at >= 4.10 V (about 93 %), `LOW` below 3.50 V, otherwise `CHARGE`. If the CHRG/STDBY taps are fitted (`USE_STATUS_PINS 1`), the sketch also prints CHARGING / FULL from the TP4056 pins.
- Optional multimeter calibration: type the measured battery voltage in the Serial Monitor; the sketch prints a correction factor to hardcode.
- No pressure, voltage or power feature is added to any data path; this is a bench check only.

## Bench charger station (added 2026-12-15, preferred)
No time to rewire the nodes, so use a spare ESP32-C3 as a standalone meter. `battery_check.ino` is unchanged. The cell is taken out of the node and put in a holder on the TP4056 (B+/B-); the TP4056 OUT+/OUT- and the ESP32 5V pin stay unconnected. The ESP32 is powered and read over its own USB cable, so the charger can be unplugged while the meter keeps reading the resting voltage. Schematic: `experiment/battery_charger_station_schematic.svg`. The node-wiring schematic above (`battery_charge_schematic.svg`) is the alternative if the tap is ever added to a node.

## Dashboard (added 2026-12-16)
`codes/calibration/battery_check/battery_dashboard.html`: one offline HTML file that reads the sketch's Serial lines over Web Serial (Chrome or Edge, 115200). Shows percent, voltage, verdict, charger state, a 5-minute voltage trace and the multimeter calibration box. Stores nothing. The sketch is unchanged. Close the Arduino Serial Monitor before connecting.

## Done means
Sketch compiles with core 3.3.12, prints V and % every 2 s, and the reading matches a multimeter within about 0.05 V after calibration.
