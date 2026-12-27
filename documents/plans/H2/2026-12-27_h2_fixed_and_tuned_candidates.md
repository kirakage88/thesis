# Plan: H2a with eight candidates (four models, fixed and tuned)

Date: 2026-12-27. Decided by the researcher; adviser agreement still needed. Must be settled before
any real fault data is scored.

This replaces "Which variant goes in the paper is not decided" in
`2026-12-26_h2_hyperparameter_tuning.md`: both the fixed settings (`h2.py`) and the once-per-model
tuning (`H2-short.py`) go in. `H2-long.py` is not used.

## The change

- **Candidates:** Isolation Forest, One-Class SVM, GMM, autoencoder, each with fixed and with tuned
  settings: 8 candidates.
- **H2a tests:** Holm across 8 candidates × 3 faults = 24 (was 12). Pass rule unchanged: TPR ≥ 80%,
  measured FPR ≤ 15%, adjusted p < 0.05 for at least one fault.
- **Best candidate:** highest pooled AUC; a fixed and a tuned version of the same model with equal AUC
  → the fixed one. No minimum margin for the tuned version.
- **H2b, H3, H4a, H4b:** use the best candidate. PCA fits of a tuned candidate reuse its 20-feature
  settings (autoencoder middle layer capped at k − 1).
- No new hypothesis.

## Settings (as in the code)

Fixed (`models/*.py`): Isolation Forest 200 trees, 256 samples; One-Class SVM RBF, nu 0.05, gamma
"scale"; GMM full covariance, 1 to 5 components by BIC; autoencoder 20-12-6-12-20, weight decay
0.0001, 200 epochs, batch 256, learning rate 0.001. Seed 42.

Tuned (`tuning.py`): 57 combinations, 5 groups of whole healthy units, gap limit 5 points, chosen once
on all healthy units. Grid and selection rule: see the 2026-12-26 plan.

## Draft edits (`Thesis II Proposal Draft-Pacaldo.docx`, highlighted yellow)

| Place | Change |
|---|---|
| Chapter 1, model-comparison objective | fixed and tuned settings; best model and setting |
| 3.1.5, after the threshold text | new "Model Settings and Tuning" passage |
| 3.1.6 H2a | eight candidates, 24 tests, tie rule, reporting, new Limitations |
| 3.1.6 H2b, H3, H4a, H4b | "model with the highest pooled AUC" → "candidate"; PCA settings (H2b); limitation (H4a) |
| 3.3 Hyperparameter Tuning | steps 3 and 8 corrected; pointer to 3.1.5 |

Backup: `documents/Thesis II Proposal Draft-Pacaldo (before tuning candidates edit).docx`.

The same edits were then copied once into the Asio and Sulibio copies (each backed up the same way), at the
researcher's request. Later draft edits go in the Pacaldo copy only.

## Not in this change (code)

Needed before real data, not built:

- a step that joins `original/` and `short/` results into one 8-candidate table, with Holm over 24, AUC
  intervals and one best candidate;
- H2b (E1 to E3) run on that best candidate with its settings; H3 and H4 the same;
- `h2_tests.R` adjusts over 12 tests today.

## Limits to report

- The best of eight is chosen on the same injected trials, so its AUC can be optimistic.
- Tuned settings are chosen using all healthy units, including the unit later judged, so a tuned
  candidate's FPR (and H4a's held-out FPR) can be optimistic.
- Tuning sees healthy units only, so it does not aim at fault detection.

## Done when

The highlighted passages are in the Pacaldo draft, the file opens, and nothing else in it changed.
