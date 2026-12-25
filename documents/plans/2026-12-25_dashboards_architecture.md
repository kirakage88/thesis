# Final dashboards: architecture

Date: 2026-12-25. Status: architecture approved 2026-12-25. Step 1 done. The dashboard's five pages are designed and filled with made-up sample data; no real data yet. Style: `2026-12-25_dashboard_and_logger_mockups.md`. Saved features: `2026-12-25_dashboards_features.md`.

**Decided by the researcher:** the final apps live in `dashboards/`; React + Vite + TypeScript. The mockups stay in `experiment/dashboard_mockups/`. The researcher then approved the architecture below, asked for stronger font contrast by weight, and for a fixed sidebar with everything fitting the screen.

## Overview

```
Logger page (React)     <- HTTP + live events ->  logger_server.py  -> trial_logger.py -> receiver (USB)
                                                                                      -> experiment/data/
Demo dashboard (React)  <- JSON files         <-  export script     <- ML scores and features
                        <- Supabase, after the thesis
```

- Python alone opens the COM port, writes the CSVs and edits metadata. React only shows state and sends commands.
- One Vite project with two pages, so both apps share the theme, cards and logo.
- Python serves the built pages at `127.0.0.1`. Node.js is needed to build them, not to use them.

## Folders

```
dashboards/
  package.json  vite.config.ts  tsconfig.json
  index.html              leads to the dashboard
  style/index.html        style sheet
  logger/index.html
  dashboard/index.html
  tools/plans.py          turns the DWG floor plans into plans.json; works on copies
  src/
    shared/      theme.css, Tabs, status, StatusCrystal and crystal (Three.js), Logo, ThemeButton
    logger/      api.ts (interface + preview), Logger, Record, EditTrials, Field
    dashboard/   Dashboard.tsx (wide layout), state.ts (shared by both layouts), one file per page; data.ts (types), source.ts (where pages get their data), sample.ts (made-up numbers), live.ts (demo mode), Guide.tsx (first visit)
      phone/     Phone.tsx (phone layout)
      map/       CampusMap.tsx (labels and buttons), scene.ts (Three.js), campus.ts (streets, places), plans.json (made by tools/plans.py)
    style/       the style sheet page
codes/experiment/logger/
  logger_server.py    new
  trial_logger.py     small change, see below
```

## Logger server

- Python standard library only (`ThreadingHTTPServer`), as in the 2026-12-15 plan.
- One worker thread owns the COM port and runs one job at a time (trial, node check, live readings, refetch). A second request while busy gets "busy" (409).
- Live updates by Server-Sent Events: state, seconds left, packets per node. The page reconnects by itself and reads the current state again, so closing or reloading the browser never stops a trial.

| Request | Does | Reuses |
|---|---|---|
| `GET /api/state` | unit, visit, busy or idle, valid trial count | `scan_unit`, `count_valid` |
| `GET /api/events` | live updates | new |
| `POST /api/trials` | start a trial | `run_trial` |
| `POST /api/abort` | abort the running trial | `collect(abort=...)` |
| `POST /api/trials/undo` | move the last trial to `INVALID/` with a reason | `move_invalid` |
| `POST /api/trials/refetch` | fetch the current data again | `refetch` |
| `POST /api/check` | check the nodes | `check_node_link` |
| `GET /api/units` | units, visits, sessions | `list_units`, `sessions_of` |
| `POST /api/edits/preview` | before and after, including `pair_id` | `preview_pairs` |
| `POST /api/edits` | save the edit | `apply` |

- Safety: listens on `127.0.0.1` only; rejects requests whose `Host` or `Origin` is not its own page (Vite's address is allowed in development only); checks every field on the server; accepts unit and trial names only if they match a folder found by the scan, never a path.

### Change to `trial_logger.py`

`run_trial` always uses the keyboard check for aborting and reports progress only by printing. Add two optional arguments, `abort` and `on_progress`, whose defaults keep today's behaviour. Nothing about sampling, checks or saved files changes.

## Demo dashboard

- Every page reads one snapshot (units, alerts, days) from `source.ts` with `useData()`. `source.set()` replaces the snapshot and every page follows, so data can change every second (built 2026-12-25; replaces the planned `listUnits`, `getScores`, `getReadings`). Now it holds the sample, or in demo mode (`?demo`) the messages of `codes/experiment/demo/demo_server.py` (`src/shared/demoFeed.ts`; its controls are `src/demo/`, page `/demo/`); exported JSON or Supabase can fill it later without changing the pages.
- Scores and thresholds are computed in Python. The browser never runs a model.
- Shows recorded trials, labelled as recorded. Synthetic data must be labelled as synthetic.
- Shows a status and the sensor group furthest from normal, never a named fault.
- Pages (designed 2026-12-25, sample data only). The page name is in the address after `#`, so the back button and reloading work.

| Page | Shows |
|---|---|
| Overview | One unit: score against the limit, one tab per sensor group; the score table has pages |
| Map | Campus, building and floor in 3D; see the features plan. Address: `#map/engg/2` |
| Units | Every unit, worst first, with its last 20 scores; tabs filter by status |
| Alerts | Open and closed alerts, the score around each one, "Mark as checked" (kept only until the page is reloaded, until there is somewhere to save it) |
| History | One unit, chosen on the campus map (its button opens the map, and picking a unit returns to History): the highest score of each day for the last 12 months, as a calendar, then every trial of the chosen month and its alerts (researcher's request, 2026-12-25). On the phone the year is shown as 12 small months |
| Setup | Theme, what the bell shows, the alert limit and the sensors. It does not set up the receiver; that stays a separate app |

- "Find a unit" opens the map, dims the units that do not match and goes to the floor of those that do. Enter opens the first match.
- Theme: light by default, with Light, Dark and System to choose from (decided by the researcher 2026-12-25).

## Layout and type rules

- Wider than 900 px: each page is exactly one screen tall (`100dvh`) and does not scroll; long lists scroll inside their card. Checked at 1440 x 900, 1366 x 650 and 1024 x 768. Below 560 px of height the page scrolls and the sidebar stays in place.
- 701 to 900 px (tablets): the page scrolls and the sidebar is fixed at the bottom.
- 700 px or narrower: a separate phone layout with a floating menu and a round map button. Checked at 390 x 844 (iPhone 14) and 320 x 640.
- Weights: headings Familjen Grotesk 700; text Atkinson Hyperlegible Next 400; large readings 300. Main buttons 600.

## Libraries

`react`, `react-dom`, `three`, `lucide-react` (icons), the two `@fontsource-variable` fonts; `uplot` when the first chart is built. Styling: the mockups' CSS variables and CSS Modules. No router, state library or component kit: each app has only a few views.

## Order

1. Scaffold `dashboards/`, theme and shared parts. **Done 2026-12-25.**
2. Logger server and Record page, tested against a fake receiver.
3. Edit trials page.
4. Side-by-side check on the real nodes (below).
5. Demo dashboard with exported JSON. **Layout filled with made-up sample data 2026-12-25** (`src/dashboard/sample.ts`, labelled "Sample data" on the page; charts in `Chart.tsx` with `uplot`). `source.ts` gets real scores instead of the sample when they exist.

**Safety rule for data collection:** the terminal logger stays the default and the fallback. The page is used for healthy collection (from 2027-01-04) only if, by 2027-01-02, it has recorded 10 complete trials on the real nodes with the same files, columns, sample counts and metadata fields as the terminal logger. The two are never run at the same time, since only one program can open the COM port.

## Replaces

- In `2026-12-15_receiver_logger_and_dashboard.md`, Option B: "view only", "plain HTML, CSS and JS", the single `dashboard.html` and polling `status.json`. Its rule that the page must never affect Option A still holds.

## Open

- What puts a unit on "watch" (H2a defines one threshold only).
- The format of the exported scores, once the ML scripts produce them.

## Done means

- `npm run build` passes with no type errors, and both pages open from the Python server with the internet off.
- Tests with a fake receiver cover start, abort, undo, a lost receiver, a page reload during a trial, and a second start while busy.
- Existing terminal commands behave as before.
