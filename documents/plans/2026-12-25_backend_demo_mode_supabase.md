# Backend, demo mode and hosting

Date: 2026-12-25. Status: saved for later, nothing built. The page is ready for live data (`2026-12-25_dashboard_review_fixes.md`). Architecture: `2026-12-25_dashboards_architecture.md`.

## Requested by the researcher

1. The dashboard updates every unit once a second.
2. A demo mode for the defense: every unit gets synthetic data, normal at first. A click on one of the sensors destabilizes its data, which raises the anomaly score.
3. Demo mode shows a QR code. Panelists scan it and see the same live data.
4. The app runs online (Vercel or a better suggestion) with Supabase and a relational schema. The schema goes into the paper, under model deployment.
5. The user can choose the model.

Everything below is a proposal.

## Recommendation

- **Hosting: Vercel, for the pages only.** The dashboard is a static site, so any static host works. Vercel builds from GitHub on every push. Cloudflare Pages is the alternative: its static requests are free and unlimited. Check Vercel's free-plan terms before any commercial use.
- **Database and live updates: Supabase.**
- **Scoring: Python on the laptop**, with the model files that `codes/hypothesis/H2/h2.py` already saves. It should not run on Vercel: PyTorch may exceed the 500 MB function limit, and a function is not a program that runs all the time.

```
Presenter page (laptop only) -> demo_server.py -> 4 models -> Supabase -> dashboard on Vercel -> panelists' phones
                                      |
                                      +-> the same dashboard on the laptop, directly (works without internet)
```

## Demo mode

- `demo_server.py` keeps one state per unit and makes new values every second, starting from the approach in `make_synthetic.py`. It makes the 20 features directly, because kurtosis and peak frequency would otherwise need 100 Hz signals.
- **Presenter page**, on the laptop at 127.0.0.1 only: choose a unit, press one of the five sensor groups to destabilize it, press again to let it recover, and "Reset all". The change builds up over about 10 s.
- The control is not on the public page, so panelists can watch but not change anything, and no login is needed.
- **QR code** opens the public dashboard in demo mode. It is made on the laptop, without an outside QR service, and the short address is shown below it.
- The label "Simulated data" is always visible, on phones too. The dashboard still names a sensor group, never a fault.
- To say at the defense: the demo shows how the system works. It is not evidence that the models detect faults, because we chose the disturbance ourselves.

### Every second, and the score

The study scores 10-s windows, and a trial score is the median of six windows. A score therefore cannot be new every second in the same sense.

- Sensor readings: new every second.
- Window score: every second, over the last 10 s. Shown as a thin line.
- Main score, status and alerts: the median of the last six separate 10-s windows. Only this is compared with the limit, since the limit was set on trial scores. It should cross about 30 to 45 s after the click, to be measured. The thin line reacts earlier.

### One score scale for four models

The models' raw scores have different scales and can be negative, while the dashboard has one limit at 1.00. Show `(score - healthy median) / (limit - healthy median)` for each model: 0 is a typical healthy trial and 1 is the limit. This does not change which trials are above the limit.

## Choosing the model

- All four models score every update. The choice only changes which result is shown, so it is immediate and each viewer can choose separately.
- Default: the best model from H2a, marked "Used in the study". Until the real results exist, no model is marked.
- Alerts belong to a model, so changing the model can change the alerts. The page says which model is shown.

## Live updates within the free plan

| Limit (Supabase Free) | Meaning here |
|---|---|
| 100 messages a second | Each delivered copy is assumed to count. One message for all 16 units reaches about 90 viewers. One message per unit would reach about 5. |
| 200 connections at once | Enough for a defense |
| 2 million messages a month | 60 viewers for one hour use about 220,000 |
| 500 MB database | Do not store every second. Store window features and scores; readings travel only in the live message. |
| Paused after about a week without activity | Open the project a few days before and again on the morning of the defense |

Use Supabase Broadcast, which its documentation recommends over Postgres Changes for scale.

## Relational schema (draft)

| Table | Main columns | Links |
|---|---|---|
| `buildings` | id, name | |
| `units` | id (`S104-1`), room, floor, unit_type | building |
| `visits` | id, visit_no, started_at, phase, fault_type, setpoint_meta | unit |
| `trials` | id, started_at, pair_id, valid, source (`recorded` or `simulated`) | visit |
| `sensor_groups` | id, name | |
| `features` | id, name, unit of measure | sensor group |
| `windows` | id, window_index (0 to 5) | trial |
| `window_features` | value; key: window + feature | window, feature |
| `models` | id, name | |
| `model_versions` | id, trained_at, limit, healthy_median, uses_pca, is_active | model |
| `window_scores` | score; key: window + model version | window, model version |
| `trial_scores` | score, above_limit; key: trial + model version | trial, model version |
| `group_distances` | sd_from_normal; key: trial + sensor group | trial, sensor group |
| `alerts` | id, status, started_at, ended_at, checked_at | unit, model version, sensor group |

- Demo data goes into its own Supabase project or schema with the same tables, so it can never mix with thesis data.
- Row-level security is on for every table. The public key may only read. Only Python on the laptop writes, with the secret key, which stays in a git-ignored file. The secret key never goes into the pages or Vercel.
- "Mark as checked" needs a login to be saved online. In the demo it stays in the viewer's browser.
- No pressure, voltage or power columns. `fault_type` is for the researchers and is not readable with the public key.
- The thesis recordings stay in CSV files, as decided. The database gets a copy of the results and is never the source for the hypothesis tests.

**Paper:** once the schema is final, add an entity-relationship diagram and a table of tables under model deployment, through the usual steps (plan, highlighted local draft, SharePoint).

## Order

1. Review fixes, with `source.ts`. **Done 2026-12-25.**
2. `demo_server.py` and the presenter page, on the laptop only. This alone is enough for the showcase.
3. Model choice.
4. Supabase tables, access rules and live updates.
5. Vercel and the QR code.
6. Rehearsal with several phones on mobile data, and once with the internet off.

**Timing:** January 4 to 6 is healthy data collection, January 5 to 7 allows no new code, and the defense may be January 8 to 11. All of this must therefore work by January 3. If time runs short, stop after step 3: the demo still works on the projector, without the QR code.

**If the internet fails at the defense:** the laptop shows the demo directly, without Supabase. Also bring a screen recording.

## To decide

- Is the 30 to 45 s delay before an alert acceptable on stage? Proposed: yes, with the thin line showing the early reaction. A faster demo would no longer follow the study's scoring.
- What puts a unit on "Watch" (still undecided). Until then the demo uses Normal and Alert only.
- Which models to demonstrate: ones trained on real healthy data after January 6, or on synthetic data. Proposed: prepare with synthetic, then swap the files, with no code change.
- Accounts: a researcher creates the Vercel and Supabase accounts and enters the keys.

## Sources (read 2026-12-25)

- Supabase: [Realtime limits](https://supabase.com/docs/guides/realtime/limits), [billing](https://supabase.com/docs/guides/platform/billing-on-supabase), [pausing](https://supabase.com/kb/faqs/platform/free-project-pausing), [Broadcast](https://supabase.com/docs/guides/realtime/subscribing-to-database-changes)
- Vercel: [function limits](https://vercel.com/docs/functions/limitations)
- Cloudflare: [Pages pricing](https://developers.cloudflare.com/pages/functions/pricing/)
- Read as search summaries only. Check the limits again before building.
