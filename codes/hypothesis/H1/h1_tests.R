# Step 4 of h1.py: H1a and H1b tests, from the pairs made by step 3.
#   Rscript h1_tests.R synthetic      (or real)
# Optional second argument: another folder holding the 03_*.csv files; third: another results folder.

suppressPackageStartupMessages(library(tidyverse))

args <- commandArgs(trailingOnly = TRUE)
which <- if (length(args) >= 1) args[1] else ""
if (!which %in% c("real", "synthetic")) stop("Give the data set: real or synthetic")

file_arg <- grep("^--file=", commandArgs(), value = TRUE)
repo <- normalizePath(file.path(dirname(sub("^--file=", "", file_arg)), "..", "..", ".."))
tables <- if (length(args) >= 2) args[2] else
  file.path(repo, "experiment", "features", if (which == "synthetic") "synthetic" else "", "H1")
results <- if (length(args) >= 3) args[3] else
  file.path(repo, "results", if (which == "synthetic") "synthetic" else "", "H1")
dir.create(results, recursive = TRUE, showWarnings = FALSE)

read <- function(name) {
  path <- file.path(tables, name)
  if (!file.exists(path)) stop(name, " is missing. Run steps 1 to 3 of h1.py first.")
  read_csv(path, show_col_types = FALSE)
}
h1a <- read("03_h1a_pairs.csv")
h1b <- read("03_h1b_pairs.csv")
warns <- readLines(file.path(tables, "03_warnings.txt"), warn = FALSE)

# One-sided Wilcoxon signed-rank (alternative: median > 0). Exact unless there are ties or zeros.
signed_rank <- function(d) {
  rough <- any(d == 0) || anyDuplicated(abs(d)) > 0
  p <- if (all(d == 0)) 1 else
    suppressWarnings(wilcox.test(d, alternative = "greater", exact = !rough)$p.value)
  tibble(p = p, method = if (rough) "approximate (ties or zeros)" else "exact")
}

# matched-pairs rank-biserial correlation, -1 to 1
rank_biserial <- function(d) {
  d <- d[d != 0]
  if (length(d) == 0) return(0)
  r <- rank(abs(d))
  sum(r * sign(d)) / sum(r)
}

# ---- H1a: units pooled, Holm over all 15 group x fault tests ----------------
per_unit <- h1a |>
  group_by(group, fault_type, unit_id) |>
  summarise(median_d = median(d), .groups = "drop")

a <- h1a |>
  group_by(group, fault_type) |>
  summarise(n = n(), median_pre = median(pre), median_post = median(post), median_d = median(d),
            effect_size = rank_biserial(d), signed_rank(d), .groups = "drop") |>
  left_join(per_unit |>
              group_by(group, fault_type) |>
              summarise(units = n(), units_positive = sum(median_d > 0), .groups = "drop"),
            by = c("group", "fault_type")) |>
  mutate(p_holm = p.adjust(p, "holm", n = 15),
         supported = p_holm < 0.05 & units_positive >= 2) |>
  arrange(fault_type, group)

# ---- H1b: each unit on its own, Holm over the 3 faults of that unit ----------
b <- h1b |>
  group_by(unit_id, fault_type) |>
  summarise(n = n(), median_d_base = median(d_base), median_d_vib = median(d_vib),
            median_delta = median(delta), signed_rank(delta), .groups = "drop") |>
  mutate(p = if_else(n < 6, NA_real_, p)) |>
  group_by(unit_id) |>
  mutate(p_holm = p.adjust(p, "holm", n = 3)) |>
  ungroup() |>
  mutate(verdict = case_when(n < 6 ~ "not testable",
                             p_holm < 0.05 & median_delta > 0 ~ "supported",
                             TRUE ~ "not supported"))

# ---- Normality of the paired values (Shapiro-Wilk), reported only ------------
# The tests above stay signed-rank whatever this shows.
shapiro <- function(x) {
  ok <- length(x) >= 3 && length(unique(x)) > 1
  test <- if (ok) shapiro.test(x)
  tibble(n = length(x), W = if (ok) unname(test$statistic) else NA_real_,
         p = if (ok) test$p.value else NA_real_)
}
normality <- bind_rows(
  h1a |> group_by(group, fault_type) |> summarise(shapiro(d), .groups = "drop") |>
    mutate(test = "H1a", values = "post - pre", .before = 1),
  h1b |> group_by(unit_id, fault_type) |> summarise(shapiro(delta), .groups = "drop") |>
    mutate(test = "H1b", values = "delta", .before = 1)
) |>
  relocate(unit_id, group, .after = values) |>
  mutate(normal = p >= 0.05)

write_csv(normality, file.path(results, "h1_normality.csv"), na = "")
write_csv(a, file.path(results, "h1a_results.csv"))
write_csv(per_unit, file.path(results, "h1a_per_unit.csv"))
write_csv(b, file.path(results, "h1b_results.csv"))

report <- function() {
  options(width = 200, pillar.sigfig = 4)
  cat("H1 results,", toupper(which), "data,", format(Sys.time(), "%Y-%m-%d %H:%M"), "\n")
  if (which == "synthetic") cat("MADE-UP DATA: shows only that the scripts run. Not for the paper.\n")
  if (length(warns) > 0) {
    cat("INTERIM: the data are not complete.\n")
    cat(paste0("  ", warns), sep = "\n")
  }
  cat("\n--- Normality of the paired values (Shapiro-Wilk; reported only) ---\n")
  print(as.data.frame(normality |> mutate(across(where(is.double), \(x) signif(x, 3)))), row.names = FALSE)
  cat("\nNot normal (p < 0.05):", sum(!normality$normal, na.rm = TRUE), "of", sum(!is.na(normality$p)), "\n")
  cat("\n--- H1a: post - pre per sensor group, units pooled (Holm over 15) ---\n")
  print(as.data.frame(a |> mutate(across(where(is.double), \(x) signif(x, 3)))), row.names = FALSE)
  cat("\nSupported:", sum(a$supported), "of", nrow(a), "tests run (15 planned)\n")
  cat("\n--- H1b: does adding vibration help? Per unit and fault (Holm over 3) ---\n")
  print(as.data.frame(b |> mutate(across(where(is.double), \(x) signif(x, 3)))), row.names = FALSE)
  cat("\nH1b overall:", if (any(b$verdict == "supported")) "SUPPORTED (at least one unit and fault)" else
    "NOT SUPPORTED", "\n")
}

text <- capture.output(report())
writeLines(text, file.path(results, "h1_results.txt"))
cat(text, sep = "\n")
cat("\nSaved in", results, "\n")
