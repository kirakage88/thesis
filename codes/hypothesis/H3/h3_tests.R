# H3 test, called by h3.py:
#   Rscript h3_tests.R <real|synthetic> <data folder> <results folder>

suppressPackageStartupMessages(library(tidyverse))

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 3) stop("Arguments: data set, data folder, results folder")
which <- args[1]
tables <- args[2]
results <- args[3]

B <- 2000

read <- function(name) read_csv(file.path(tables, name), show_col_types = FALSE)

show <- function(x) print(as.data.frame(x |> mutate(across(where(is.double), \(v) signif(v, 3)))), row.names = FALSE)

# Mann-Whitney U / (n_post * n_pre)
auc_of <- function(score, post) {
  n1 <- sum(post)
  n0 <- length(post) - n1
  (sum(rank(score)[post]) - n1 * (n1 + 1) / 2) / (n1 * n0)
}

# one column of scores per version -> one row per unit, fault and pair_id, pre_* and post_*
scores <- read("H3_scores.csv")
versions <- intersect(c("raw", "pmv", "clo05", "clo10", "const01"), names(scores))
pairs <- scores |>
  filter(phase %in% c("pre", "post"), !is.na(pair_id)) |>
  select(unit_id, fault_type, pair_id, phase, all_of(versions)) |>
  pivot_wider(names_from = phase, values_from = all_of(versions), names_glue = "{phase}_{.value}") |>
  drop_na()

auc_pairs <- function(rows, v) {
  pre <- pairs[[paste0("pre_", v)]][rows]
  post <- pairs[[paste0("post_", v)]][rows]
  auc_of(c(pre, post), rep(c(FALSE, TRUE), c(length(pre), length(post))))
}

auc <- sapply(versions, \(v) auc_pairs(seq_len(nrow(pairs)), v))

# the same resampled pairs for both versions, within each unit x fault
strata <- split(seq_len(nrow(pairs)), list(pairs$unit_id, pairs$fault_type), drop = TRUE)
set.seed(42)
delta <- replicate(B, {
  rows <- unlist(lapply(strata, \(s) s[sample.int(length(s), replace = TRUE)]))
  auc_pairs(rows, "pmv") - auc_pairs(rows, "raw")
})
lower <- unname(quantile(delta, 0.025))
upper <- unname(quantile(delta, 0.975))
verdict <- if (lower > 0) "SUPPORTED" else if (upper < 0) "NOT SUPPORTED (PMV is worse)" else
  "NOT SUPPORTED (no clear difference)"

info <- readLines(file.path(tables, "H3_info.txt"))
out <- tibble(pairs = nrow(pairs), auc_raw = auc[["raw"]], auc_pmv = auc[["pmv"]],
              delta_auc = auc_pmv - auc_raw, lower95 = lower, upper95 = upper, verdict = verdict)
write_csv(out, file.path(results, "h3_results.csv"))

# sensitivity: each version against the raw features, and against the main PMV run
others <- setdiff(versions, c("raw", "pmv"))
sensitivity <- read("H3_sensitivity_pmv.csv") |>
  filter(version %in% others) |>
  mutate(auc_version = unname(auc[version]), delta_auc = auc_version - auc[["raw"]],
         change_from_main = auc_version - auc[["pmv"]])
write_csv(sensitivity, file.path(results, "h3_sensitivity.csv"))

rates <- read("H3_rates.csv")
pmv <- read("H3_pmv_summary.csv")
speeds <- read("H3_air_speed.csv")
write_csv(rates, file.path(results, "h3_rates.csv"))
write_csv(pmv, file.path(results, "h3_pmv_summary.csv"))
write_csv(speeds, file.path(results, "h3_air_speed.csv"))

# warnings from the H2 data check, if any
a1 <- file.path(dirname(tables), "H2", "A1_report.txt")
warns <- character()
if (file.exists(a1)) {
  text <- readLines(a1)
  warns <- text[-seq_len(grep("^warnings: ", text))]
}

report <- function() {
  options(width = 200)
  cat("H3 results,", toupper(which), "data,", format(Sys.time(), "%Y-%m-%d %H:%M"), "\n")
  if (which == "synthetic") cat("MADE-UP DATA: shows only that the scripts run. Not for the paper.\n")
  if (length(warns) > 0) cat("INTERIM: the data have warnings.", warns, sep = "\n")
  cat(info, sep = "\n")
  cat("\nAUC, pre against post; 95% paired bootstrap of the difference, B =", B, "\n")
  show(out)
  cat("\nTPR and FPR (descriptive)\n")
  show(rates)
  cat("\nPMV values\n")
  show(pmv)
  cat("\nRoom air speed used: see h3_air_speed.csv (", nrow(speeds), "rows )\n")
  cat("\nSensitivity (descriptive)\n")
  show(sensitivity)
  cat("\nH3:", verdict, "\n")
}
text <- capture.output(report())
writeLines(text, file.path(results, "h3_results.txt"))
cat(text, sep = "\n")
cat("\nSaved in", results, "\n")
