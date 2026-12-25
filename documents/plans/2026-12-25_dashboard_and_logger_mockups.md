# Demo dashboard and trial logger: layout and style mockups

Date: 2026-12-25. Status: blank-card mockups built, waiting for the researchers' review. No data is connected.

## Chosen by the researcher

- Layout from the "Verification stats" reference; content ideas from the CarePath and smart home references.
- Two-colour, Nord-style scheme; no pure black or white; cool status colours; Minor Third type scale "for now"; two fonts; logo = `designs/logo_2.svg`.
- The logger is a simpler version of the dashboard in the same style, for logging and editing trials.

## Files

`experiment/dashboard_mockups/`: `index.html` (style sheet), `dashboard.html`, `logger.html`. Each is one self-contained file. Edit the sources in `src/`, then run `build.py`.

## Style

- Graphite `#2A303C` and frost `#A9CFDB`, with ghost white `#F7F9FC` surfaces; light and dark themes.
- Status (light / dark): normal `#10A08F` / `#2DB3A2`, watch `#7A74DE` / `#8580E6`, alert `#A81C55` / `#D4457C`, offline `#758195` / `#8A95A8`. Always shown with an icon and a word. Normal, watch and alert passed the colour-blind check in both themes.
- Headings: Familjen Grotesk. Text and readings: Atkinson Hyperlegible Next. Scale: 16 px × 1.2.

## Open points

- `2026-12-15_receiver_logger_and_dashboard.md` makes the laptop web page view-only. A logger page with Start, Undo and Save changes that, so the plan needs an update before any real logger page is built. The terminal logger stays as it is until then.
- The models are unsupervised: the dashboard may show a status and which sensor group differs most, never a named fault.
- "Watch" needs a definition (for example a score between two limits). H2a defines only one threshold.
