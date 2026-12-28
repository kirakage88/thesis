# H2: step C runs all eight candidates

Asked by the researcher 2026-12-29. The method does not change (see
`2026-12-27_h2_fixed_and_tuned_candidates.md`); only how it is run.

## Code (`codes/hypothesis/H2/h2.py`)

- Step C fits the four models with fixed settings and then with tuned settings, without asking between
  models, and ends by listing the settings used.
- Steps D1 to D4 compare the eight candidates and write to `combined/`. Step F1 is removed.
- `H2-short.py` and `H2-long.py` work as before. `tuning.py` and the model files are not edited, so
  finished scores stay valid.
- Update the tests, the H2 to H4 README files and the messages in `h3.py` and `h4.py` that name F1.

## Guide (`documents/guides/`)

- Rewrite section 7 around the single run, and redraw `images/h2_steps.png`.
- Fix the other places that name four commands or F1. Rebuild the Word and PDF copies.

## Done when

The H2, H3 and H4 tests pass and no guide copy or README tells the reader to run F1.
