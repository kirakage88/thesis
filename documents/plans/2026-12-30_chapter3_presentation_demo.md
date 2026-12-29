# Chapter 3 presentation demo

Final, 2026-12-30. Target: ready by 2027-01-03, built on the synthetic data; real results are loaded as files after fitting.

## Goal

One offline page that explains most of Chapter 3 during the slide presentation, in the logger and dashboard theme.

## Live and visual parts

**Live (computed in the page):** one hypothetical new unit, one 60-s trial.
`20 features x 6 windows -> scale -> (PCA) -> score -> median of six -> compare with the threshold`

The new unit has no pre or post trials, so there is no test on it.

**Visual only:** everything else: data collection, raw signals to features, training on healthy data, 20-fold unit cross-validation, the threshold, TPR and FPR, AUC, grid search, Wilcoxon, Holm, bootstrap, PMV, H4.

## Files

| File | Change |
|---|---|
| `codes/experiment/demo/export_present.py` (new) | Reads the H2 outputs and writes `present_bundle.json` |
| `codes/experiment/demo/test_export_present.py` (new) | Export test; also writes the scoring fixture |
| `dashboards/present/index.html`, `dashboards/src/present/` (new) | The page |
| `dashboards/vite.present.config.ts` (new), `package.json` | `npm run build:present` makes one self-contained HTML file |
| `dashboards/tests/present*.test.ts(x)` (new) | Scoring parity and the walk-through |

Reused without changes: `src/shared/theme.css`, `ThemeButton`, `Tabs`, three.js, uPlot, `codes/animations/illustration.json`. The existing demo and dashboards are not touched.

## Bundle

Written from `A2_scaler.csv`, `E1_pca_loadings.csv`, the saved `.joblib` models (fixed and tuned), the `*_rates.csv` lines, the saved scores and result tables, and `C_*_tuning.csv`. It also carries the INJ-1 pre and post trials (from `experiment/features/injected_windows.csv`) for Random and Pre-fill. It carries `"simulated": true` or `false`. A missing table (H3, H4 not run) is left out and its screen says it is illustrative.

No hyperparameter values go into any screen. The settings are inside the trained models.

## Setup page

- Load `present_bundle.json` (a synthetic one is built in).
- Optionally replace mean and standard deviation (CSV or JSON, columns as `A2_scaler.csv`) and PCA eigenvectors (as `E1_pca_loadings.csv`). If they differ from the ones the models were trained with, a warning stays on screen.
- Choose fixed or tuned settings. No hyperparameter fields anywhere.
- Everything is checked on load: 20 named features in the right order, numbers only, six windows.

## Input form

A typed form: the 20 features (grouped by sensor) by the six windows. Features are calibrated values in their own units. The result updates as values change.

| Control | Does |
|---|---|
| Random | Healthy-looking values: a random INJ-1 pre trial plus small noise. Spreads stay at 0 or above, and delta T follows inlet minus outlet |
| Pre-fill | A recorded trial as it is: a pre trial (normal), or a post trial for blocked return air and reduced fan speed. Blower imbalance has no recording yet, so its preset is made up and labelled so |
| Copy to all windows | Repeats one window's values in the other five |
| Load CSV or JSON | Fills the form from a file |
| Reset | Back to the last filled values |

**Colours:** a value typed higher than the filled one turns **green** with an up arrow, lower turns **red** with a down arrow, and equal shows no colour. The comparison is with the last Random, Pre-fill or file load. The colours show direction only, not good or bad; the arrows keep it readable without colour. Editing an inlet or outlet mean also updates the delta T mean.

The pre trials stand in for healthy data until healthy units are recorded. They come from one residential unit, so the form says so. On the synthetic-trained fixed models they score normal (checked 2026-12-30: 39 of 40 for Isolation Forest, 40 of 40 for the other three). The badge reads "Models trained on simulated data", because the values typed in are real and the models are not.

Presets are shown as they score; nothing is adjusted to force a result.

## Scoring in the page

Ported to TypeScript, higher score = more abnormal, as in `models/`:

| Model | Exported | Score |
|---|---|---|
| Isolation Forest | Every tree (children, feature, threshold, node sizes), sample size | `2^(-mean path / c(n))`; inputs rounded to float32 as scikit-learn does |
| One-Class SVM | Support vectors, weights, gamma, intercept | `-decision_function` |
| GMM | Weights, means, precision Cholesky factors | negative log-likelihood |
| Autoencoder | Layer weights and biases | mean squared rebuild error |

Each model shows its own score and threshold; the scales are not comparable.

PCA on/off is enabled only for the highest-AUC candidate (the only one with an `E2` model).

## Screens

Guided order, about 5 minutes. Items marked * are live.

1. Set-up: the unit, four nodes, sampling rates, ESP-NOW to the laptop.
2. Healthy units and fault injection: pre, post, recovery on a timeline.
3. Raw signals to 20 features: animated signals cut into six windows (no input here).
4. *Scale: value, mean, standard deviation, z.
5. *PCA on/off: eigenvectors, components kept.
6. Training on healthy data: 20-fold unit cross-validation, line at the 95th percentile; nested folds for the false alarm rate.
7. *Scoring: the four models, one picture each (random splits, boundary, clusters, bottleneck), after clips 10 to 13.
8. *Median of the six window scores.
9. *Compare with the threshold: normal or anomaly.
10. TPR and FPR: a movable line over saved trial scores, counts update.
11. AUC: ROC curve drawn as the line moves; the pairs-ranked view beside it (clip 16).
12. Grid search: combinations light up and one is chosen, shown as "combination 1 of N", no values.
13. Verdicts: Wilcoxon and Holm, bootstrap interval, H1 and H2.
14. PMV on/off (H3, four ambient features become one) and one card for H4.

## Two modes

Changed again 2026-12-30: a zooming flowchart, following the researcher's `flowchart.svg`. This replaces the scrolling tree and the screen list above where they differ; the mockup is the reference.

- Three columns: live demo, healthy training, injected testing. Each box is a slide. Scroll zooms into it, the next scroll zooms out one step (this box, the next ones and their neighbours, not the whole chart) with the next path marked, and the next zooms into that box; scrolling up reverses it.
- At a fork, the zoomed-out view is where pointing picks a path.
- Zoom switch: off shows the whole chart and only moves the highlight. "Whole chart" button and Esc.
- Starts on the live demo data (the 20 features).
- Chart (corrected against h2.py and tuning.py, replaces the second SVG's order): healthy features -> grid search once -> (a) threshold: 20 folds, then the final model on all 20, which scores the injected trials -> TPR, Wilcoxon, AUC; (b) FPR: lock 1 unit, 19 folds give its own line, train on all 19, score the locked unit. Pass or fail = Wilcoxon + TPR + FPR; AUC picks the best of 8. Scaling and PCA are fitted inside each fold.
- AUC is computed from the injected pre and post trial scores (h2_tests.R), not from TPR or FPR; the AUC card says so.
- Grid search: model buttons, then a 2D map of that model's two tuned settings (names and values from tuning.py, shown on the axes): IF 4 x 2, OCSVM 5 x 5, GMM 5 x 3, AE 3 x 3.
- FPR branch starts with a level 1 card (one unit locked away); it and the level 2 training card run on one clock.
- Limitation: grid search (H2-short) sees all 20 units, including the one FPR later locks away, so FPR of the tuned candidates may be slightly optimistic.
- One window is selected everywhere (table column, Scoring, Median), as in CNN Explainer; in Scoring its numbers move its dot and its score.
- Right-button or middle-button drag moves the canvas; the next scroll frames it again.
- Ctrl + scroll zooms by hand towards the pointer. Zooming in past 70% of a card's framed size opens the card by the pointer.
- After moving or zooming by hand, the card nearest the pointer is outlined and a scroll up zooms into it; scroll down returns to the framed view. Without that, scrolling follows the path.
- Final models, Scoring and Result show one model at a time, large, chosen with a button group; the choice carries across the three. Final models and Scoring animate continuously (made-up 2D points); a Pause button on the card or the space bar pauses everything.
- Scaling: two features whose axes have different lengths stretch to the same -3 to +3 length.
- Cross-validation: 20 unit boxes; the testing box (one colour) moves along the training boxes (another), with a fold counter and a Pause button.
- Changes to the drawn flowchart: grid search comes before cross-validation; final models come before TPR and FPR (they score the fault trials); the AUC arrow back is labelled "repeat for each model", since no choice made with fault data goes back into training.
- Not on the chart, so not in the mockup: set-up drawing, H1, H2b, H3, H4 verdicts. Open.

## 2D and 3D

A toggle on the data and model screens. 3D is PC1 to PC3 of the scaled features, labelled as a projection; no model boundary is drawn there as if exact. Pictures of how each model works are labelled as illustrations.

## Constraints

- Works from a double-clicked file with no internet: fonts and data inlined.
- "Simulated data" badge on every visual screen unless the bundle says real.
- Say "20-fold unit cross-validation".
- Theme variables only; light and dark; readable on a projector; reduced motion respected.
- The single-file build needs one new npm package (`vite-plugin-singlefile`), or a short inline script if it is not wanted.

## Backup

An auto-play switch runs the guided path by itself; screen-record it once and put the video in the slides.

## Order of work (stop after any phase and it is still usable)

1. Layout of every screen: `experiment/dashboard_mockups/chapter3_demo_layout.html`, approved before any page code. Its step numbers (it adds the trial input as its own step before Scale) replace the screen numbers above.
2. Scoring engine: export, TypeScript scoring, parity test.
3. Setup page, input form and the live steps.
4. Training, TPR and FPR, AUC, grid search and verdict screens.
5. Set-up, fault injection, raw signals, PMV and H4 screens, map, 3D, auto-play.

## Done when

- TypeScript and Python scores agree on the fixture for all eight candidates and the PCA one (1e-6; Autoencoder 1e-4), with the same normal/anomaly result.
- The built file opens with Wi-Fi off, and both modes work by keyboard.
- Random, Pre-fill, the green and red marks, and Reset work and are tested.
- Loading a new bundle changes the data and badge without rebuilding.
- `npm test` and the Python test pass.

## Status (2026-12-30): phases 2 to 4 built; phase 5 built except a better 3D

Build: `python codes/experiment/demo/export_present.py`, then `npm run build:present` in `dashboards/`; open `dashboards/dist-present/index.html`.

Where the build differs from the plan above:

- The chart is plain TypeScript and JavaScript taken from the mockup. React, `ThemeButton`, `Tabs`, three.js and uPlot are not used; 3D is a turned projection drawn in SVG.
- No new packages: a small plugin in `vite.present.config.ts` puts everything in one HTML file.
- The grid search screen shows the values and gaps (asked for on 2026-12-30), not only lit squares.
- Recorded trials for Random and Pre-fill are the real ones in `experiment/features/injected_windows.csv`; the models are trained on simulated data.
- Level 2 scores of the two-level false alarm rate are not saved by `h2.py`, only each fold's line, so that card shows which units are scored and no score values.
- The toy animations on the Final models card are illustrations on made-up points and say so.
- Phase 5: set-up card above the healthy dataset; the two feature cards show the raw signals of one real pre trial; the injected dataset card is the fault timeline with saved scores; H3 and H4 cards hang under pass or fail and FPR.
- H3 and H4 were rerun on 2026-12-30 on the current simulated data (the saved ones were older than H2). The export warns when H2b, H3 or H4 are older than H2.
- With Windows animations off, every card now shows where its animation ends.
- Auto-play (`autoplay.ts`): a header button walks 31 cards in story order, about 5 minutes, ending on the whole chart. Space pauses; a click, scroll or other key stops it. Recording it is still to do.
- Added: `h2_tests.R` (AUC step) writes `h2a_auc_threshold.csv`, the best threshold on the ROC curve and its percentile among the healthy held-out trial scores, shown on the AUC card. Descriptive only: it is chosen with the fault trials, so the H2a line stays the 95th percentile.\n- Added: a second tree, "Raw data to score", with the table layouts and no values. It is not part of auto-play.\n- H1 is not on the result screen: the saved H1 results still name loose front panel.
- The PCA steps were rerun on 2026-12-30 (`h2.py --set synthetic --from E1`), so H2b matches the current H2a results.

