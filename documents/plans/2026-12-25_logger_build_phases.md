# Trial logger web app: build phases

Date: 2026-12-25. Status: **approved 2026-12-25. Phases 1 to 7 built and tested with the pretend receiver on 2026-12-25; not yet run on the real receiver. The phase 8 script is written; the check on the real nodes is still to be done.**
Architecture: `2026-12-25_dashboards_architecture.md`. Modal: `2026-12-25_dashboards_features.md`, section 3.

Build one phase at a time and stop after each for the researcher's check.

| Phase | What works at the end | Needed by 2027-01-02 |
|---|---|---|
| 1. Hooks and pretend receiver (built) | Terminal logger unchanged, plus automatic tests with no hardware | Yes |
| 2. Server, start and stop (built) | A simulated trial runs from the page | Yes |
| 3. Unit, visit and results (built) | A real trial can be recorded from the page | Yes |
| 4. Undo, refetch, node check (built) | Everything needed for a full visit | Yes |
| 5. Disconnect modal (built) | A lost receiver or logger program cannot be missed | Yes |
| 6. Edit trials page (built) | Labels edited, and sessions or single trials made invalid, in the browser | Yes |
| 7. Live tab (built) | Latest reading of each node, with no trial running | No, optional |
| 8. Check on the real nodes (script ready) | Decision: page or terminal for healthy collection | Yes, this is the deadline itself |

Changes from the suggested split:
- The Record page is split in two (phases 3 and 4).
- The page is connected in phase 2, so there is something to see early.
- Edit trials stays before the real-node check: the researcher wants it ready for collection (2026-12-25).

**Cut-off:** if phase 5 is not accepted by 2026-12-31, healthy collection uses the terminal logger and the rest waits. If only phase 6 or 7 is late, phase 8 goes ahead without it: `trial_editor.py` edits trials, and `l` in the terminal shows live readings.
**Freeze:** after phase 8 passes, `trial_logger.py`, `logger_server.py` and the built page do not change until healthy collection ends. Any change means repeating phase 8.

## Rules for every phase

- Sampling, trial checks, saved files and terminal behaviour stay the same.
- Tests use temporary folders only, never `experiment/data/`. They never read `supabase_secrets.json`; current rows are made up.
- No commits and no branch changes unless the researcher asks. `dashboards/src/dashboard/` and `src/style/` are not touched.
- The look of the page stays: same cards, colours, fonts and spacing, and no page scroll above 900 px wide (checked at 1440 x 900, 1366 x 650 and 1024 x 768).
- Every phase ends with all Python tests and `npm run build` passing.

**Before phase 1:** `trial_logger.py`, `trial_editor.py` and `dashboards/` hold uncommitted work. Committing them first gives a version to go back to.

## Decisions

### Starting it

```powershell
python codes/experiment/logger/logger_server.py
```

- It opens the receiver, serves the built page and opens the browser at `http://127.0.0.1:8765/logger/`. Options: `--port` (default COM11), `--out`, `--nodes`, `--no-browser`, `--simulate`, `--dev`.
- The window stays open and prints the same text as the terminal logger. Ctrl+C aborts a running trial, waits until it is saved, then quits.
- If the receiver is missing, the server still starts and the page says so.
- `dashboards/dist/` is not in git, so it must be built on the laptop used for collection (`npm --prefix dashboards run build`). If it is missing, the server prints that command.
- `--simulate` uses the pretend receiver, about 10 times faster, and a temporary data folder. The page says "Simulation, nothing is kept". It cannot be combined with `--out`.
- `--dev` also accepts requests from Vite's address. `vite.config.ts` passes `/api` on to port 8765.

### Terminal prompts become a setup form

The four boxes at the top (Unit, Visit, Phase, Fault) stay and show the current values. Clicking one opens a setup form in a `<dialog>`. It is locked during a trial.

| Terminal | Page |
|---|---|
| `unit_id` | Text box suggesting existing units. Same rules (`sanitize_unit_id`, `find_unit_dir`). Blank is not offered; the terminal still allows it |
| List of earlier sessions | Short list: visit, phase, fault, valid and invalid counts, dates |
| Continue the last visit or start a new one | Two buttons, "New visit 4" (chosen first, as in the terminal) and "Continue visit 3". They fill the defaults |
| `visit_id` | Filled in, can be changed |
| `phase`, `fault_type`, `room_air_speed_method` | Drop-downs with the options in `trial_editor.FIELDS` |
| `unit_type`, `location` | The unit's earlier values |
| `setpoint_meta`, `room_air_speed` | Number boxes, blank allowed |

- Defaults follow the terminal: a new visit keeps only `unit_type` and `location`; continuing keeps everything.
- Python works out the defaults and checks the form. `unit_setup` itself is not changed; a test gives the terminal and the server the same answers and compares the metadata.
- Saving the form is the same as pressing `n`: it creates the unit folder, runs `renumber_pairs` and starts a new `session_id`. Changing pre to post is done here, starting from the current values.
- **New (agreed 2026-12-25):** a label the feature script would skip cannot be saved. A new visit to a healthy unit starts as `normal` / `none`; an `INJ-` unit needs a phase and a fault. When continuing, earlier blanks stay blank, because the trial count treats blank and `normal` as different groups.

### Stages of a trial, including the current node

| Stage | Main card says | Current node's row |
|---|---|---|
| `starting` (clock check, up to a few seconds) | Starting | blank |
| `recording` (60 s) | Recording, seconds left | "After the trial" |
| `finishing` (5 s of late packets, then up to 90 s for Supabase, then saving) | Finishing: "Current data 480 of 600" | "480 of 600" |
| `saved` or `complete` | Trial saved, or Visit complete | tick |
| `incomplete` | Trial not complete, with reasons | reason |
| `stopped` | Trial stopped | blank |

- The other nodes show packets received, such as "42 of 60". A node with no new packet for 3 seconds is marked, so a dead node is seen during the trial instead of after it.
- Stop works only while recording. It does nothing in the first second, because Start and Stop share a place and a double click would abort the trial.
- The next trial cannot start before the current data is in, as now.
- When the planned count is reached (20, or 10 for recovery) Start is disabled and "Next unit" takes its place. The terminal allows extra trials; the page does not.

### Incomplete trials, sensor problems and INVALID

- **Incomplete:** reasons come from the saved metadata in plain words, followed by "Moved to INVALID. Record it again." The trial takes no square in the visit card.
- **Complete with small sensor problems:** "Trial saved" plus the problem, for example "probe B: only 58 of 60 readings valid".
- **Visit card:** "12 of 20, 2 invalid". The page has no list of invalid trials and no restore button, as decided on 2026-12-24.
- **Undo:** takes the newest valid trial of the current unit, visit, phase and fault, read from the folder, so it still works after a restart. A dialog names the trial and its time and asks for an optional reason.

### Two kinds of lost connection

| | Receiver lost | Logger program lost |
|---|---|---|
| Noticed by | Python | The page |
| How, idle | Reads the port about once a second; a pulled cable gives an error | The live connection closes, or no signal for 5 s |
| How, during a trial | `collect` gets the same error and reports it at once | The same |
| The trial | Saved as far as it got and moved to `INVALID/`. If the cable was already out at Start, nothing is recorded and the page says so | A running trial is lost, as when the terminal window is closed |
| The modal says | Plug the receiver back in | Start the logger program again, with the command |
| Closes | By itself if no trial was cut short; otherwise after Continue | By itself, once the page has read the state again |

- Reconnecting is tried every second with no time limit (the terminal stops after 60 s).
- Opening the port can fail in two ways and the page says which: not found, or in use by another program such as the terminal logger.
- The receiver prints a status line every 5 s. If the port is open but silent for 12 s, the page shows a warning, not the modal.
- While waiting for Supabase the port is not read, so a cable pulled then is noticed when the wait ends. That trial's packets are already in.
- Reloading or closing the browser changes nothing: the trial continues, and the page reads the state again.

### Server

- One worker thread owns the port and does one job at a time. A second request gets 409 with a plain message.
- `GET /api/events` sends the whole state after each change (at most 4 times a second while recording) and a signal every 2 seconds.
- Beyond the endpoints in the architecture: `GET /api/setup?unit=` (earlier visits and defaults) and `POST /api/setup` (save the form).
- Two Windows details, both tested here: Python's server lets a second copy use the same port unless `allow_reuse_address = False`, and `.woff2` has no known file type, so the server sets its own list of types.
- A trial that cannot be saved (for example, a full disk) is reported as that. The terminal reports every such error as a receiver problem.

### `LoggerApi`

Each phase adds to the interface, and the preview and the server version must both have the new parts or the build fails.

```ts
type Link = 'connecting' | 'ok' | 'silent' | 'receiver-lost' | 'receiver-not-found' | 'port-busy' | 'server-lost';
type Stage = 'setup' | 'ready' | 'starting' | 'recording' | 'finishing' | 'saved' | 'incomplete' | 'stopped' | 'undone' | 'complete';

interface NodeView { id: 1 | 2 | 3 | 4; state: 'unknown' | 'checking' | 'connected' | 'weak' | 'missing' | 'receiving' | 'silent'; got?: number; want?: number; note?: string }

interface LoggerState {
  link: Link; mode: 'real' | 'simulation' | 'preview';
  setup: Setup | null;               // unit, visit, phase, fault and the other fields
  stage: Stage; progress: number; secondsLeft: number;
  saved: number; invalid: number; planned: number;
  nodes: readonly NodeView[]; checking: boolean;
  last: { name: string; complete: boolean; problems: string[]; canRefetch: boolean } | null;
  cutShort: boolean;                 // the modal waits for Continue
}

interface LoggerApi {
  getState(): LoggerState; subscribe(onChange: () => void): () => void;
  start(): Promise<void>; stop(): Promise<void>; undo(reason: string): Promise<void>;
  refetch(): Promise<void>; checkNodes(): Promise<void>; acknowledge(): Promise<void>;
  getSetup(unit: string): Promise<SetupOptions>; saveSetup(setup: Setup): Promise<void>;
}                                    // phase 6 adds a separate EditApi
```

- A command that is refused rejects with a message the page shows.
- `/logger/` uses the server. `/logger/?preview` keeps today's pretend trial, with no server needed.
- `api.ts` keeps the types; the preview moves to `previewApi.ts` and the server version goes in `serverApi.ts`.

---

## Built in phases 3 and 4: differences from the text above

- `LoggerState` has `problems` (instead of `last`), `undoable` and `refetch` (the trial each button would act on), and `invalid`. `LoggerApi.undo` and `refetch` take that trial's name, so a stale page cannot act on another trial. `getUnits` was added.
- Undo, refetch and check have their own endpoints: `/api/trials/undo`, `/api/trials/refetch`, `/api/check`; the unit list is `/api/units`.
- A node check works before a unit is chosen.
- Until phase 5, a lost receiver shows a message, and the program reconnects at the next Start or node check. A receiver missing at start no longer stops the program.
- The setup form lists every saved visit of the unit (visit, phase, fault, valid and invalid counts, dates), newest first. Choosing a row continues it; "New visit" starts the next one. This replaces the two buttons of phase 3 (asked by the researcher, 2026-12-25).
- `--web-port` was added.
- The progress ring uses the circle's real length. With `pathLength="1"` it filled completely in Firefox and Zen (the researcher's browser), so check new SVG work in Zen.

## Built in phases 5 to 7: differences from the text below

- The receiver's condition is its own field, `receiver` (`ok`, `silent`, `lost`, `busy`, `not-found`), with `cutShort` and `live`; `link` stays the page's connection to the program.
- The pop-up has "Edit trials without it": editing saved trials needs no receiver, so it is not shown on that tab. A cut-short trial still shows everywhere until Continue.
- The Edit page previews by itself after a change (about 1 s on 145 trials), with no preview button. `pair_id` changes come from `trial_editor.pair_changes`.
- The editor tests are in `test_logger_server.py`, not a separate `test_trial_editor.py`. The terminal editor's printed preview was compared before and after: the same.
- Live readings: `POST /api/live`, asked about once a second; they stop 3 s after the last request. The current node is read on its own thread.

## Phase 1. Hooks and pretend receiver

**Goal:** let other code follow and stop a trial, without changing the terminal logger.

**Files:** `codes/experiment/logger/trial_logger.py` (small change), `fake_receiver.py` (new), `test_trial_logger.py` (new).

**Behaviour**
- Optional arguments, all unused by default. This is more than the two in the approved architecture, because progress and node results are also only printed today:
  - `run_trial(..., abort=abort_key_pressed, on_progress=None)`
  - `collect`, `wait_for_current` and `refetch`: `on_progress=None`
  - `check_connections(..., on_result=None)`: each node's verdict, signal, latest reading and, after a failed trial, the reason
- `fake_receiver.py` stands in for the serial port. It answers `s`, `c` and `a` in the receiver's real line format, and can drop packets, silence a node, send invalid probe readings, freeze vibration, or be unplugged and plugged in again. It also makes the current node's rows.

**Tests**
- Complete trial, abort, unplugged receiver, missing node, sensor failure, late current rows, node check.
- Before and after: the old and new `trial_logger.py` get the same pretend data. Printed text, CSV bytes and metadata must match, apart from times and IDs.

**Done when:** all tests pass and the before-and-after comparison shows no difference.

**You can try:** use the terminal logger as usual. Nothing looks different.

## Phase 2. Server, start and stop

**Goal:** one simulated trial from the page, start to finish.

**Files:** `logger_server.py` and `test_logger_server.py` (new, in `codes/experiment/logger/`); `dashboards/vite.config.ts`; in `dashboards/src/logger/`: `api.ts`, `previewApi.ts` and `serverApi.ts` (new), `main.tsx`, `Logger.tsx`, `Record.tsx`, `logger.module.css`.

**Behaviour**
- Server with the worker thread, `/api/state`, `/api/events`, `/api/trials`, `/api/abort` and the built pages.
- The page shows the real stages, seconds left and packets per node. Start and Stop work.
- Only `--simulate` runs in this phase, with unit `TEST-1`. Without it the server refuses, because units cannot be chosen yet.

**Tests**
- Start, stop, second start while busy, page closed and reopened during a trial, two pages open, Ctrl+C during a trial.
- Refused: wrong `Host` or `Origin`, a body that is not JSON, a path outside `dist/`, a second server on the same port.
- The server's trial folder matches the terminal function's for the same pretend data.

**Done when:** tests pass, and a simulated trial works in the browser at the three screen sizes with the internet off.

**You can try:** `python codes/experiment/logger/logger_server.py --simulate`. Start a trial, reload the page halfway, then stop one.

## Phase 3. Unit, visit and results

**Goal:** record real, correctly labelled trials.

**Files:** `logger_server.py`, `test_logger_server.py`; `SetupDialog.tsx` (new), `Field.tsx`, `Record.tsx`, the three API files, `logger.module.css`.

**Behaviour**
- Setup form, visit count and results as described under Decisions.
- The server now also runs with the real receiver.

**Tests**
- Same answers in the terminal and the page give the same metadata: new unit, new visit, continued visit, different letter case, pre to post.
- Every label the form accepts is accepted by `labels()` in `extract_features.py`.
- Names such as `..`, `INVALID`, `trial_1` and `a/b` are refused. The form is refused during a trial.
- Counts of 20, 20 and 10; Start disabled when the visit is complete.

**Done when:** tests pass, and a simulated visit of 20 trials ends with "Visit complete".

**You can try:** a full simulated visit. Then, if the nodes are at hand, one real trial with `--out` set to a test folder outside `experiment/data/`. This finds serial-port surprises before phase 8.

## Phase 4. Undo, refetch, node check

**Goal:** no need to go back to the terminal during a visit.

**Files:** `logger_server.py`, `test_logger_server.py`; `UndoDialog.tsx` (new), `Record.tsx`, the three API files, `logger.module.css`.

**Behaviour**
- Undo asks first, then uses `move_invalid` and `renumber_pairs`.
- "Get current data again" appears only when the last trial is missing current rows. If the trial becomes complete, it returns from `INVALID/` as now.
- Check nodes fills the Nodes card one node at a time: connected, weak or no reply, signal strength and the latest raw reading. After an incomplete trial it also says why that trial failed.
- Continuous live readings come in phase 7. The "abort nodes" command stays in the terminal. A new START already restarts the nodes.

**Tests:** undo with and without a reason, undo after a restart, nothing to undo, `pair_id` after undo, refetch with nothing new, partly new and complete rows, check with a weak and a silent node, all refused while busy.

**Done when:** tests pass and each action works in the browser with the simulation.

**You can try:** in the simulation, undo a trial, check the nodes, and get late current data.

## Phase 5. Disconnect modal

**Goal:** a lost connection cannot be missed.

**Files:** `logger_server.py`, `test_logger_server.py`; `ConnectionDialog.tsx` (new), `Logger.tsx`, the three API files, `logger.module.css`.

**Behaviour**
- As in "Two kinds of lost connection". The page behind is blurred and cannot be used; Escape and clicking outside do nothing.
- In `--simulate` only, typing `unplug` or `plug` in the server's window acts it out.

**Tests:** unplugged while idle, during a trial and during a node check; plugged in again; receiver missing at start; port in use; silent receiver; server stopped and started again.

**Done when:** tests pass, the modal appears within about 2 seconds in the browser, and the cut-short trial is in `INVALID/`. With the real receiver: pull the cable once while idle and once during a trial.

**You can try:** the same two cable pulls, and closing the server's window.

## Phase 6. Edit trials page

**Goal:** what `trial_editor.py` does, in the browser.

**Files:** `logger_server.py`, `test_logger_server.py`, `trial_editor.py` (move the `pair_id` summary out of the printing code so both can use it), `test_trial_editor.py` (new); `EditTrials.tsx`, `editApi.ts` (new), `logger.module.css`.

**Behaviour**
- Pick a unit, a visit and a session, or "All sessions". Lists show valid and invalid counts and dates.
- Fields start at the current value or "Mixed". An untouched field is not changed; each field can be cleared. Phase and fault are locked for "All sessions".
- Now and After saving show the changed fields and the `pair_id` changes, from `preview_pairs`. Save is enabled only after a preview, and is refused if the files changed since.
- Same label rule as the setup form. The editor's chosen trials include the ones in `INVALID/`, as now.
- Mark as invalid works on a session or on single trials ticked in it (new: the terminal editor only does whole sessions). It needs a reason, shows the count and asks first. There is no restore, as decided.
- Refused while a trial is running.

**Tests:** the terminal editor and the page make the same edit on two copies and the files match; mixed values; clearing; all sessions; invalidating a session and a single trial; files changed after the preview.

**Done when:** tests pass and an edit on a temporary copy matches the terminal editor's.

**You can try:** edit and invalidate a session in a copy of `INJ-1`.

## Phase 7. Live tab

**Goal:** what `l` in the terminal does, in the browser: watch the sensors while mounting and aiming them, with no trial.

**Files:** `logger_server.py`, `test_logger_server.py`; `Live.tsx` (new), `Logger.tsx`, the three API files, `logger.module.css`. No change to `trial_logger.py`.

**Behaviour**
- A third tab, **Live**, after "Edit trials" in the top switcher (place chosen by the researcher, 2026-12-25).
- One card per node with its latest raw reading and signal strength, updated about once a second: ambient temperature, RH and probes A, B, C (with their roles); current in amps with the age of the row, and a warning if clipped; vibration ax, ay, az in g; airflow in m/s. "No reply" when a node does not answer.
- Needs no unit. Nothing is saved.
- Asks the nodes only while the tab is open and visible. Leaving the tab frees the receiver, so Start works right away. During a trial or a node check the tab says the readings are paused.
- Not included: the vibration plot and spectrum of `vibration_live.py`.

**Tests:** readings from all nodes; a silent node; no current rows; polling stops after leaving the tab; a trial started straight after; no files written.

**Done when:** tests pass, the tab fits one screen at the usual sizes (checked in Zen too), and the switcher fits on a narrow screen.

**You can try:** in the simulation, open Live, then go back and start a trial.

## Phase 8. Check on the real nodes (by 2027-01-02)

**Goal:** decide whether the page is used for healthy collection.

**Files:** `compare_trials.py`, `test_compare_trials.py` (new; the script only reads trials); the result is added to this plan. If it passes, `documents/guides/hypothesis_scripts_guide.md` and `AGENTS.md` get the start command.

**Commands** (from the repo folder; `npm` is not needed, the logger serves the built page). The data goes in `calibration/espnow/logger_check/`, where the script looks by default.

- Page: `python codes/experiment/logger/logger_server.py --out calibration/espnow/logger_check/page`
- Terminal: `python codes/experiment/logger/trial_logger.py --out calibration/espnow/logger_check/terminal`
- Check: `python codes/experiment/logger/compare_trials.py`

The script prints PASS, FAIL or NOT FINISHED with what is still to do. It also runs the feature script (outputs in a temporary folder, so step 4's copy is not needed). It cannot see how the page behaved, so the reload, the pop-ups, Live and Edit trials are checked by eye.

Tried on 2026-12-25: 10 trials made by the server with the pretend receiver have the same format as the 40 valid trials in `INJ-1` (read only) and give 60 windows. Tests: `test_compare_trials.py`.

**Procedure** (researcher at the nodes, data in a test folder outside `experiment/data/`)
1. Node check, then 10 complete trials from the page. In one of them, reload the browser.
2. Three complete trials with the terminal logger, to confirm that phase 1 did not harm the fallback.
3. Pull the receiver's cable once while idle and once during a trial. Stop one trial and undo one.
4. Run `compare_trials.py` on both sets, then `extract_features.py` on a copy.

**Pass**
- All 10 page trials are complete, with the same files, columns, sample counts and metadata fields and types as the terminal's. The 40 valid trials now in `INJ-1` all share one set of 28 fields, so they are a second reference (read only).
- `extract_features.py` accepts all 10 and gives 60 windows.
- Everything in step 3 behaves as described above.

**If it fails:** use the terminal logger from 2027-01-04. There is no partial use.

**You can try:** this phase is the trial run. Recording 13 trials at the pace of the 2026-12-24 session (about 75 s each) is about 17 minutes, plus setup and step 3.

## Later, not planned here

A list of invalid trials, and the dashboard's map and sidebar names.

---

## Answers from the researcher (2026-12-25)

1. Edit trials is built before healthy collection, to correct metadata mistakes and to make some trials invalid.
2. The page refuses labels that the feature script would skip.
3. The refetch problem below is fixed first.

### Refetch problem found while planning

`refetch()` looks only at sample counts and restarts, not at `sensor_problems`. If a trial failed for a dead sensor **and** its current rows were late, refetching marks it complete and moves it out of `INVALID/`. Confirmed on a made-up trial with a dead probe. No valid trial now in `experiment/data/` is affected (40 checked, read only).

**Fixed 2026-12-25:** refetch checks the sensors again and keeps the trial incomplete if one failed. A trial that was aborted or lost its receiver also stays incomplete, since the same gap applied to one stopped in the last 5 seconds.
