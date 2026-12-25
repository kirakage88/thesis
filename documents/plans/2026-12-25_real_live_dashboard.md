# Real live dashboard: Supabase and Vercel

Date: 2026-12-25. Status: steps 1 and 2 are done, and the page is published at https://thesis-dashboard-eta.vercel.app and connected to the new Supabase project (still empty). Not yet run with the real nodes (step 3). Must work by January 3 (no new code January 5 to 7).

## Decided by the researcher (2026-12-25)

- **Real live dashboard:** Vercel + Supabase, real data only. At the defense it follows one aircon for about an hour, for about five viewers.
- **Demo dashboard:** the laptop program `codes/experiment/demo/demo_server.py`, as built. There is no QR code.
- **Changed later the same day:** the researcher asked to try the online dashboard with simulated data of one unit, and for a reset in Setup. This replaces "simulated data never goes to Supabase". See "Simulated data and reset".
- Every unit of the study is always listed. Units without live data show as "Offline".
- For now the units are the 16 in the DWG drawings (floors 1 and 2). The researchers will send the final 20.

This replaces steps 4 and 5 and the schema draft in `2026-12-25_backend_demo_mode_supabase.md`.

## How the data moves

```
ambient, vibration, airflow nodes -> receiver -> USB -> live_dashboard.py -> Supabase -> dashboard on Vercel
current node -> Wi-Fi -> its own Supabase project ------^
```

- The nodes record 60 s after each START. The program sends a new START every minute, so no firmware changes. Up to two seconds a minute are missing between two recordings, because the last packets must arrive first.
- The program and the trial logger both need the receiver's USB port, so only one of them can run at a time.
- Raw samples are not sent. Trials for the thesis are still recorded with the trial logger; this program saves no raw files.

| What | How often |
|---|---|
| Readings (calibrated) | every second, shown about 3 s after they were measured |
| Window of 10 s: 20 features, and the score of each model | every 10 s |
| Score shown, status and alerts: median of the last six windows, as in the study | every 10 s |

## Rules

- **Features** come from the functions and constants in `extract_features.py` and `calibration.json`. A test compares them with that script on recorded trials.
- **A sensor node is missing:** its readings are empty and the others go on. A window gets a score only when all 20 features are there.
- A window needs every sample, as in the study. The six windows of a score must lie within 80 s, so one lost window does not stop the scores for a minute.
- **Scores need models trained on real healthy data** (`experiment/features/H2/`, after January 6). Until then the unit shows readings and "No score", never "Normal". The program refuses to send scores of the synthetic models.
- The page shows no named fault, and no pressure, voltage or power.

## Simulated data and reset

- `codes/experiment/live/simulate_live.py` sends one unit (`S104-1` unless `--unit` is given) from the demo's generator, 10 minutes of the past first and then every second. Keys 1 to 5 disturb a sensor group.
- Its rows have `simulated = true`. The page says "Simulated data" while any of them is in the database.
- The two never mix: `live_dashboard.py` does not start while simulated data is there, and the simulation refuses a unit with real measurements.
- **Setup, Reset data** deletes only the simulated data, or everything. Units and trial recordings stay.
- The page is public, so the database asks for a code. A researcher sets it in the SQL Editor with `select set_reset_code('...')`. Only a hash is saved, and ten wrong codes lock it for 15 minutes.
- Tested on the laptop against a local copy of the database. The updated `supabase_setup.sql` is in the real project and the page is published (2026-12-25). Sending simulated data to the real project and resetting it there are not tried yet.
- How to use it: `Dashboard and Demo Guide.pdf` (source `documents/guides/dashboard_and_demo_guide.html`).

## Tables (`codes/experiment/live/supabase_setup.sql`)

| Table | One row is | Linked to |
|---|---|---|
| `buildings` | one building | |
| `units` | one aircon | building |
| `readings` | one second of one unit | unit |
| `windows` | 10 seconds of one unit, with its 20 features | unit |
| `models` | one trained model and its limit | |
| `scores` | one model's result for one window | window, model |
| `alerts` | one period above the limit | unit, model |
| `features` | what a feature means, and its healthy values | |

The page also uses three views made from these tables: `last_seen`, `window_scores` and `minute_scores`.

`readings` and `features` were added to the six tables discussed first: the live charts need readings between two windows, and the page needs the healthy values to say how far a group is from normal.

- **Access:** everyone with the public key can read and nobody can write with it. The laptop writes with the secret key, in `codes/experiment/live/supabase_secrets.json`, which Git ignores.
- It is a **new** Supabase project, separate from the current node's.
- The thesis recordings stay in CSV files. The database is never the source for the hypothesis tests.

## The page

- The online build shows only this data, never the sample. Without a connection every unit is offline.
- It asks for new rows once a second, and pauses while the page is hidden.
- `VITE_SUPABASE_URL` and `VITE_SUPABASE_KEY` (the public key) are set in Vercel before building.
- Proposed: only the researchers can open it, with Vercel's own login protection.

## Order

1. Tables, access rules, live program, page. Tested on the laptop with recorded trials.
2. A researcher creates the Supabase project, runs the SQL file and enters the keys.
3. Test with the real nodes, then publish.
4. After January 6: put in the real models. No new code.

## Open

- The final 20 units, and the unit at the defense (it must be in `units`).
- Engineering floors 4 and 5 on the map. Units there are listed, but not drawn yet.
- `E101-1` is used twice in the site inspection sheet.
- Paper: diagram and table of the tables under model deployment, once this is final.
