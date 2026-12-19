# Plan: Python logger and T4a fake-data setup (2026-12-17)

Builds on `2026-12-15_receiver_logger_and_dashboard.md` (Option A) and `2026-12-17_current_node_wifi_supabase_fallback.md`. Where this differs, this wins.

**Decision (researcher, 2026-12-17):** the current node uploads to Supabase over Wi-Fi during the trial; the logger fetches its rows after the other nodes' data has arrived. No separate merge script.

## Files
- `codes/experiment/logger/trial_logger.py`: sends START, reads the receiver, fetches current rows by UTC time window, writes one folder per trial, checks completeness. `--refetch <folder>` fetches the current rows again later.
- `codes/experiment/logger/supabase_secrets.example.json`; the real `supabase_secrets.json` holds the **secret** key and is git-ignored.
- `espnow_test_receiver.ino`: add the payload (hex) to each `D` line.
- `espnow_test_sender.ino`: `START_MODE 1`; stop after an exact packet count (the time-based stop could drop the 60th packet).
- `current_wifi_test.ino`: unchanged, used as node 2.
- `calibration/espnow/T4_*.md`, `T5_*.md`: node 2 goes over Wi-Fi.

## Choices
- Samples are placed on the 600 steps by packet number, not by arrival time. Node 2 is placed from the first sample at or after START, then by its own sample number.
- The laptop measures its offset from internet time (NTP) so the window matches node 2's clock.
- Probes are not in T4a: the test sender sends none and their rate is undecided. Columns stay empty.
- Serial and payload formats are test formats; the real node firmware may change them.

## Done
Logger passes a simulated trial (complete and with losses), both sketches compile, T4a instructions updated. Running on boards is the researchers' step.
