# Normality check for H1

Files: `codes/hypothesis/H1/h1_tests.R`, `codes/hypothesis/H1/README.md`,
`documents/guides/hypothesis_scripts_guide.md`, Google Doc THESIS ROADMAP ("Clean Roadmap" tab).

- Shapiro-Wilk (`shapiro.test`) on the values the signed-rank tests use: H1a `post - pre` for each
  sensor group x fault (units pooled), H1b `delta` for each unit x fault.
- Descriptive only: H1a and H1b stay Wilcoxon signed-rank whatever the result, and no verdict,
  Holm family or existing output column changes.
- Saved to `h1_normality.csv` and listed in `h1_results.txt`. Empty result when n < 3 or all values are equal.
- The proposal draft (3.1.6) is not edited here.

Done: step 4 runs on the synthetic set, `h1_normality.csv` has one row per test,
and `h1a_results.csv` and `h1b_results.csv` are unchanged.
