# Plan: special case, current node uploads to Supabase over Wi-Fi (2026-12-17)

**Status:** fallback only. No code written. Use it only if the current node (board 2) still cannot reach R over ESP-NOW after T3 (reposition, move R, TX power). This is an exception to the 2026-12-15 decision that Supabase is not used during the experiment, for this node only.

## Case
- Nodes 1, 3 and 4: unchanged (ESP-NOW to R, USB, Python logger).
- Node 2: connects to the site Wi-Fi as a station and uploads its readings to a Supabase table.

## Design
1. **Time:** node 2 cannot rely on hearing START from R. It gets the clock from NTP and stamps each batch with UTC milliseconds. The laptop logger records each trial's START and end in UTC (laptop clock synced the same day).
2. **Recording:** node 2 samples and uploads continuously; the trial is cut out afterwards by time.
3. **Batches:** one row per second holding 10 readings, with `node_id`, `boot_id`, `seq`, `t_first_utc_ms`, `samples`. Gaps in `seq` show lost rows.
4. **Buffering:** keep unsent batches in RAM and retry. A reboot loses them, so the trial is repeated.
5. **Merge:** a script exports the rows for each trial's time window into that trial's folder, in the same CSV layout as the other nodes. Raw files are not edited afterwards.
6. **Secrets:** Wi-Fi password and Supabase key go in a `secrets.h` that is listed in `.gitignore`. Never commit them or copy the ones in the old testing sketches. Row-level security: the node's key may only insert.

## Before relying on it
- The site needs a 2.4 GHz network with internet that reaches the panel. Check the signal there first: the same weak radio may not reach the router either.
- If that router is near the panel but uses another channel than 1, it does not affect node 2 (it no longer uses ESP-NOW). Keep R and the other nodes on channel 1.
- Test: ten 60-s trials, 600 samples each, no gaps in `seq`.
- Time alignment: switch a load on during a trial and compare its time in node 2's data with another node. Target under 500 ms (proposed). This is looser than the 50 ms ESP-NOW target, so confirm it is enough for the 10-s windows.

## Paper
The draft describes one ESP-NOW path for all nodes. If this case is used, the data-collection section needs a sentence for node 2.
