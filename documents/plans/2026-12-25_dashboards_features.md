# Dashboards: saved features

Date: 2026-12-25. Status: the map (1) is built with sample statuses, the sidebar names (2) and the logger's pop-up (3) are built. Architecture: `2026-12-25_dashboards_architecture.md`. Points marked (proposed) are suggestions, not the researcher's words.

## 1. Dashboard: choose a unit on a map

**Built 2026-12-25** (where this differs from the text below, this wins)
- Three.js, not SVG, as the researcher asked. Campus, then floor, then unit.
- Floors 1 and 2 of both buildings, drawn from the DWG files in `documents/floorplan/` by `dashboards/tools/plans.py`. Walls, glass, columns, rooms and the 16 units on these floors come from the drawings, and so do their IDs (S104-1, E204-2 and so on).
- The two floors are lined up by their columns: 28 of 29 match in SBM, 49 of 50 in Engineering.
- Going up, the second floor comes down onto the first while its walls grow to full height. Going down, it lifts off again. The stairs pass through openings in the floor. With reduced motion the change is immediate.
- Engineering floors 3 to 5 show an empty floor and "The plan of this floor is not added yet." DWG files exist for the fourth and fifth, only a PDF for the third.
- Approximate, not measured: floor height (3.4 m), wall height, the shape of the steps, the streets and the surrounding blocks.
- A button inside each building hides the unit names; room and building names stay. A hidden name still shows while its unit is pointed at, focused or searched for, and the choice is remembered.
- Still open: the inspection sheet lists more units on the first floor of Engineering than its drawing shows (`E101-1` is used twice).

**Requested**
- Clicking "Find a unit" opens the map. It replaces the whole main section; the sidebar and search bar stay where they are.
- First view: a simplified, videogame-style map of XU with only the SBM building and the College of Engineering Building, side by side.
- Clicking a building shows its first floor. Floors change like a Zelda dungeon map, but with the floor control below the map and arrows only.
- Each aircon is a rectangle. Hovering shows its name; clicking selects it.

**Details (proposed)**
- Three steps: campus, floor, unit. Selecting a unit closes the map and the dashboard shows that unit. A back button and Escape go up one step.
- Floor control: left arrow, "Floor 1 of 5", right arrow. An arrow is disabled at the lowest or highest floor. Left and right keys do the same.
- "Main section" means the large card and the right column together.
- Typing in the search bar highlights matching units and moves to their floor.
- The rectangle's colour and icon show the unit's status. Keyboard focus shows the name as hovering does; on touch, the first tap shows the name and a second tap selects.
- A floor with no listed units still appears, with a short note saying so.
- Drawn as SVG React components from simplified floor plans, with no map library.

**What we already have**
- Floor plans in `documents/floorplan/`: Engineering, ground to fifth floor (PDF); SBM, ground and second floor (PDF). To be redrawn as simple room outlines.
- `Site Inspection Thesis.xlsx`: ID, room, brand and room use of 30 units.

| Building | Floor | Units listed |
|---|---|---|
| SBM | 1 | 4 |
| SBM | 2 | 1 |
| Engineering | 1 | 6 |
| Engineering | 2 | 7 |
| Engineering | 3 | 0 |
| Engineering | 4 | 6 |
| Engineering | 5 | 6 |

**Needed from the researchers**
- The position of each unit inside its room; the sheet gives only the room.
- Unique IDs. `E101-1` is used twice (conference room and admin office), and `E101`, `E102`, `E403`, `E501`, `E502` and `E503` have no unit number. The map needs one ID per unit, matching the logger's `unit_id`.
- The unit count: the sheet lists 30, `AGENTS.md` says 31 were identified.

## 2. Dashboard: names of the sidebar buttons

**Requested:** a way to see the name of each sidebar button.

**Built 2026-12-25 (chosen by the researcher, replaces the open and close button proposed below):** pointing at an icon, or reaching it with the keyboard, shows its name under it, and the other icons move aside with a soft bounce, like water. With reduced motion set on the computer, the name appears without movement.

**Details (proposed)**
- A button at the top of the sidebar opens it to show icons with names, and closes it again. The main section narrows to make room, so everything still fits the screen. The choice is remembered.
- When closed, hovering or focusing an icon shows its name at once in a label beside it.
- On phones, short names sit under the icons in the bottom bar.

## 3. Logger: receiver disconnected

**Requested:** when the receiver disconnects, everything blurs and an important modal appears on top.

**Details (proposed)**
- Native `<dialog>` opened with `showModal()`, which blocks the page behind it. It cannot be closed with Escape or by clicking outside while the receiver is missing.
- It says what happened, what to do (plug the receiver back in) and what happened to the trial. The logger already saves what was collected and moves an incomplete trial to `INVALID/`; the modal says so.
- It keeps trying to reconnect. If no trial was cut short, it closes by itself once the receiver is back. If one was, it stays until the researcher presses Continue, so the lost trial is not missed.
- The terminal logger notices a lost receiver only while it is using the port. The server must also check between trials, about once a second.
- If the page loses the Python server instead, the same modal says that the logger program has stopped, since the fix is different.

**Test:** unplug the receiver while idle and in the middle of a trial; the modal appears within about 2 seconds, and the trial folder ends up in `INVALID/`.

## Libraries (recommendation)

Use small libraries for hard, specific jobs and no component kit (such as MUI, Ant Design or shadcn/ui).

| Need | Choice |
|---|---|
| Charts | `uplot` |
| 3D logo, icons | `three`, `lucide-react` (already in) |
| Map | `three` |
| Sidebar, name labels | Own React components and CSS |
| Modal | Native `<dialog>` |
| Floor and page transitions | The browser's View Transitions (already in); add `motion` only if these fall short |
