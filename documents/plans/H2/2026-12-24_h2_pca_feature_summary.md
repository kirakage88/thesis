# Per-feature summary for step E1 (PCA)

Files: `codes/hypothesis/H2/h2.py` (`step_e1`), `codes/hypothesis/H2/README.md`, `documents/guides/hypothesis_scripts_guide.md`.

E1 also writes `E1_pca_summary.csv`, one row per feature:

- `PCn_share_percent`: squared loading × 100, for each kept component (each column sums to 100).
- `retained_percent`: the part of the feature's healthy variance that the kept components retain,
  sum over kept PCs of (explained variance × loading²) divided by the same sum over all PCs.
- `largest_share_in`: the kept component where the feature has its largest share.

It also prints `retained_percent` per feature, lowest first. Descriptive only: it says nothing about
which features detect faults. E2, E3 and every existing output stay unchanged.

Done: E1 runs on the synthetic set, the share columns sum to 100, and retained values lie in 0–100.
