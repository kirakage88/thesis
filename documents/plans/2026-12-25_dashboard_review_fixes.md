# Dashboard: review findings and fixes

Date: 2026-12-25. Status: all 16 fixed 2026-12-25. The tables describe `dashboards/` at commit 94d0bb2, before the fixes.

**Where the fix differs from the table, or needs a note**
- 1: the status buttons stay; one is disabled when no unit has that status. On Alerts they only pick a unit that had an alert.
- 4: `source.ts` holds the sample and has `set()` for new data. Nothing sends live data yet. Checked in the browser with changed sample data once a second.
- 6: reproduced by a test, which fails with the old code. While a new unit is looked up, the fields below it are locked, so they cannot keep the last unit's visit. Not tried with the real receiver.
- 7: when the last open alert is checked, the page follows it to the Closed tab.
- 10: the title takes the focus only when the focused button is gone.
- 13: `/` leads to the dashboard, and the style sheet is at `/style/`. The logger's logo is no longer a link.
- 14: `npm run build:online` writes `dist-online/` without the logger and the style sheet. `npm run build` still writes `dist/` for `logger_server.py`.
- 16: `npm test` (Vitest and jsdom, new development packages). It does not draw charts or 3D, so look at those in a browser.

"Tested" means it was reproduced in the running page. "Read" means it was found in the code and not reproduced.

## Fix before the live demo

| # | Where | Problem | Fix |
|---|---|---|---|
| 1 | `dashboard/Dashboard.tsx`, status buttons under the crystal | Tested. With every unit normal, clicking Alert, Watch or Offline finds no unit and the whole page goes blank. Demo mode starts exactly like this. | Remove these buttons (they only exist to look at the design), or disable a status no unit has. |
| 2 | `dashboard/Units.tsx`, `Dashboard.tsx`, `phone/Phone.tsx`, `sample.ts`: `scores[19]` | Tested. A unit with fewer than 20 trials blanks the page. A newly added unit has fewer. | Use the last score, and "–" when there is none. |
| 3 | `shared/start.tsx` | Tested through 1 and 2. Any error in one card removes the whole page. | One error boundary around the page with a Reload button. |
| 4 | `sample.ts`, `state.ts`, `Units.tsx`, `Dashboard.tsx`, `phone/Phone.tsx`, `map/CampusMap.tsx` | Read. Units, order, counts, alerts, map statuses and the calendar's year are worked out once, when the page loads. Nothing can change afterwards. | The `source.ts` from the architecture plan, read through one hook. |
| 5 | `dashboard/Chart.tsx` | Read. New data destroys and rebuilds the chart and closes its tooltip. At one update a second, the tooltip would keep disappearing. | Keep the chart and call `setData`; rebuild only when the lines, the theme or line/bars change. |

## Fix before healthy data collection

| # | Where | Problem | Fix |
|---|---|---|---|
| 6 | `logger/SetupDialog.tsx`, effect on `[api, unit, current]` | Read. Every state message from the logger program makes a new `current`, which looks the unit up again and throws away what was typed. It can happen when the receiver goes silent or comes back while the form is open. | Depend on the unit ID only, and keep a form that was already changed. Test with `--simulate`. |

## Everyday use

| # | Where | Problem | Fix |
|---|---|---|---|
| 7 | `dashboard/Alerts.tsx` | Tested. The crystal's status buttons, or "Mark as checked", can leave the details showing an alert that is not in the open tab, with nothing selected. | Follow the alert to its tab, and select the next open alert after checking one. |
| 8 | `map/CampusMap.tsx`, key handler | Tested with simulated keys. Alt+Left (the browser's Back) also changes the floor. Escape in the search box also leaves the building. | Ignore keys pressed with Alt, Ctrl or Cmd. In the search box, Escape only clears the text. |
| 9 | `dashboard/Chart.tsx` label | Tested. On Alerts and History, screen readers are told that "the table view lists the values", but those pages have no table. | Put the highest and latest score in the label, or add the table button there. |
| 10 | Page changes | Tested. After "Open unit", keyboard focus is lost, so Tab starts again at the top. | Move focus to the page title when the page changes. |
| 11 | `cards.module.css` `.dot`, `theme.css` | Measured. In the dark theme the white icon on Normal (2.46) and Offline (2.87) is below the 3:1 guideline; so is Normal on the night card in the light theme. Grey text on the soft card is 4.37, just under 4.5. | Dark icons on the lighter status colours, and a slightly lighter grey. |
| 12 | `shared/ThemeButton.tsx` | Tested. It does not tell screen readers whether dark is on. | Add `aria-pressed`. |

## Before putting it online

| # | Where | Problem | Fix |
|---|---|---|---|
| 13 | `index.html`, logo links | Read. The address `/` opens the style sheet, and so does the logo. | `/` opens the dashboard; the style sheet moves to `/style/`. |
| 14 | `vite.config.ts` | Read. The logger page would be published too, although it only works on the laptop. | Leave it out of the online build and hide its link there. |
| 15 | HTML pages | Read. No tab icon. | Add the logo as an SVG icon. |
| 16 | `package.json` | Read. The logger program has tests; the page has none. | A few tests for 1, 2, 7 and the new `source.ts`. |

## What held up

Type check and build passed after the last code change, and `npm audit` reports no known vulnerabilities. Opening and closing the 3D map 12 times gave no warnings and lost no 3D context. Wrong addresses fall back to a valid page or an empty floor. No button or field on Overview lacks a name. No unused styles were found.
