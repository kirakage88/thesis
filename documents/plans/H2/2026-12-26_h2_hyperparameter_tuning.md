# Plan: hyperparameter tuning before H2a

Date: 2026-12-26. **Status: built 2026-12-26 as two variants, to compare them (see "Two variants").** Which goes in the paper: see `2026-12-27_h2_fixed_and_tuned_candidates.md`.

If built, this replaces "Model settings (proposed)" and "Group F: Exploratory tuning" in
`2026-12-23_h2_scripts.md`: tuned settings become the main H2a analysis instead of fixed settings.

## Two variants

`H2-long.py` is the procedure below. `H2-short.py` uses the same grid and rule but tunes once per model on all healthy units and keeps those settings in every fit (faster; its FPR may be optimistic). `h2.py` keeps the fixed settings. Outputs: `H2/original`, `H2/short`, `H2/long`. The code is in `tuning.py`; the model files are unchanged. Which variant goes in the paper is not decided, and should be decided before real fault data is scored.

## Goal

1. A fixed list of settings for each of the four models.
2. A grid search: every combination in the list gets the gap computation.
3. H2a uses the four tuned models.

## 1. Grid

| Model | Setting | Values | What a higher value does | Combinations |
|---|---|---|---|---|
| Isolation Forest | trees (`n_estimators`) | 100, 200 | steadier scores | 8 |
| | samples per tree (`max_samples`) | 64, 128, 256, 512 | finer detail of the training data | |
| One-Class SVM | `nu` | 0.01, 0.05, 0.1, 0.15, 0.2 | tighter boundary, more training points outside | 25 |
| | `gamma` (times "scale") | 0.125, 0.25, 0.5, 1, 2 | more complex boundary | |
| GMM | components | 1, 2, 3, 4, 5 | more complex | 15 |
| | covariance | spherical, diagonal, full | from simplest to most complex | |
| Autoencoder | middle layer | 2, 3, 6 | more complex | 9 |
| | weight decay | 0.0001, 0.01, 0.1 | simpler (stronger penalty) | |

57 combinations in total (widened from 31 on 2026-12-27, because the winners on synthetic data sat at
the edges of the old grid; middle layer 10 was dropped). `H2-long` is no longer planned to be run (too slow); the grid is
shared, so it would use the same values. All other settings stay as in the current model files (RBF kernel;
autoencoder 20-12-middle-12-20, 200 epochs, batch 256, learning rate 0.001; seed 42). The GMM's BIC
choice is removed, since the grid now picks the number of components.

## 2. Gap computation

It runs inside every fit of steps C1 to C3, using only that fit's training units. So the held-out
unit, the H2a line and the injected units never influence the choice.

For each combination:

1. Split the training units into 5 groups (fixed by seed, whole units).
2. Fit the scaler and model on 4 groups.
3. Score all trials (median of six windows) of the 4 groups and of the 5th.
4. Line = 95th percentile of the 4 groups' trial scores.
5. Training FPR and held-out FPR = share of trials above the line.
6. Repeat for all 5 groups and average. Gap = held-out FPR − training FPR.
7. Autoencoder and GMM only: also average the held-out reconstruction error or log-likelihood.

## Selection rule (fix before any real result is seen)

1. Keep combinations with gap ≤ 5 percentage points. If none, keep the one with the smallest gap.
2. Among those, pick:
   - Autoencoder: lowest held-out reconstruction error
   - GMM: highest held-out log-likelihood
   - Isolation Forest, One-Class SVM: held-out FPR closest to 5%
3. About equal (within one standard error over the 5 groups): pick the simpler one. Order, simplest
   first, compared left to right:
   - Isolation Forest: fewer samples, then fewer trees
   - One-Class SVM: smaller `gamma`, then smaller `nu`
   - GMM: fewer components, then spherical, diagonal, full
   - Autoencoder: smaller middle layer, then larger weight decay

The 5-point limit is our own choice, not a standard. Raise it with the adviser.

## 3. H2a with the tuned models

- C1 (line) and C2 (nested FPR): each fit tunes on its own training units, then refits on all of them.
- C3 (final models): the same rule once on all healthy units, then score the injected trials.
- D1 to D4: unchanged.
- E2 (H2b): the draft says both versions use the same model settings. Each PCA fit reuses the settings
  chosen by the matching 20-feature fit; no new tuning. The autoencoder's middle layer stays capped at
  k − 1.
- H3 and H4 (not built yet) must follow the same rule.

## Files

| File | Change |
|---|---|
| `codes/hypothesis/H2/models/{iforest,ocsvm,gmm,autoencoder}.py` | `fit(X, log=None, **settings)`; add `GRID` (simplest first) |
| `codes/hypothesis/H2/models/tuning.py` (new) | gap computation and selection rule |
| `codes/hypothesis/H2/h2.py` | tune inside each fit; save `C_<model>_tuning.csv` (fit, combination, both FPRs, gap, error or log-likelihood, chosen); E2 reuses choices; signature includes the grid |
| `codes/hypothesis/H2/test_h2.py` | tuning never sees the left-out unit; changing injected data changes no choice; rerun is identical |
| `codes/hypothesis/H2/README.md`, `documents/guides/hypothesis_scripts_guide.md` | describe the step |

## Cost

For `H2-short`, 57 combinations × 5 groups = 285 extra fits (`H2-long` would be that × 211). Not timed. Time the
autoencoder on the synthetic set first. If it is too slow, decide on a smaller grid before real data.

## Paper

The draft has a "Hyperparameter Tuning" section (end of 3.3, before 3.4), but it is generic textbook
steps with a train, validation and test split, and gives no settings. A later plan must replace it with
the grid, the gap computation and the selection rule, and check that 3.1.5 agrees, before results are
reported.

## Limits

- The gap uses healthy data only. It measures how well "healthy" carries over to unseen units, not
  fault detection.
- Underfitting is checked only for the autoencoder and GMM.
- Different fits may choose different settings. Report how often each was chosen.

## Done when

- `python codes/hypothesis/H2/h2.py --set synthetic --yes` finishes and saves the four tuning tables.
- The new tests and the existing ones pass.
- Time per model is recorded.
