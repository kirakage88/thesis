# Plan: current node firmware (2026-12-18)

Fourth real node sketch. Replaces the fake counter in `current_wifi_test` with SCT-013 readings. Builds on `2026-12-17_current_node_wifi_supabase_fallback.md` and the `sct013_calibration` sketch; where they differ, this wins.

## Files
- `codes/experiment/current_node/current_node.ino`, plus `secrets.h` (git-ignored; copied from `current_wifi_test`), `secrets.example.h` and `supabase_setup.sql` (same table `current_readings`; nothing new to create).

## Behaviour
- **No START mode** (decided 2026-12-18): the node records and uploads all the time; the logger cuts each trial out by UTC time.
- SCT-013-030 on GPIO1, 12-bit, 11 dB, 1 kHz in its own FreeRTOS task (priority 4, one reading per 1 ms tick) so uploads never disturb sampling.
- One sample = RMS of 100 ms (100 readings, mean removed, 6 cycles at 60 Hz) × 30 A/V: **raw amps at the node, 10 Hz.** Calibration and the number of turns are applied on the laptop.
- A window with a reading above 2450 mV or below 100 mV (ADC limit) is sent as `null`; the logger turns it into NaN and the sensor-problem check counts it.
- One Supabase row per second = 10 samples, timestamp = UTC time of the row's first window (NTP); batched uploads, 10-minute buffer, oldest dropped when full; rows are kept until the upload succeeds.
- Serial: `LIVE,amps..,clipped..` every 2 s; `STAT,...` every 5 s with uploaded, waiting, dropped, errors, clipped_windows, http, rssi.

## Logger (same day)
- `--sensor espnow` runs ambient + vibration + airflow together (real data, no Wi-Fi node, no Supabase secrets needed), saved in `calibration/espnow/real_data_tests/espnow/`.
- Null samples become NaN; the live view shows the latest current in amps.

## Done
Compiles. Bench check by the researchers: no load reads near 0 A, a known load gives a plausible current, `LIVE` agrees with `sct013_calibration`, and `c`/`l` in the logger show new rows.
