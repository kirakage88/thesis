# H4 statistics, called by h4.py:
#   Rscript h4_tests.R <real|synthetic> <data folder> <results folder>

suppressPackageStartupMessages(library(tidyverse))

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 3) stop("Arguments: data set, data folder, results folder")
which <- args[1]
tables <- args[2]
results <- args[3]

B <- 2000

read <- function(name) read_csv(file.path(tables, name), show_col_types = FALSE)
show <- function(x) print(as.data.frame(x |> mutate(across(where(is.double), \(v) signif(v, 3)))), row.names = FALSE)
interval <- function(x, level) {
  tail <- (1 - level) / 2
  unname(quantile(x, c(tail, 1 - tail), na.rm = TRUE))
}

# ---- H4a: unseen against seen false positive rate ---------------------------
trials <- read("H4_trials.csv")
per_unit <- trials |>
  group_by(unit_id) |>
  summarise(trials = n(), flagged_out = sum(flag_out), flagged_in = sum(flag_in), .groups = "drop")

gap_of <- function(rows) {
  (sum(per_unit$flagged_out[rows]) - sum(per_unit$flagged_in[rows])) / sum(per_unit$trials[rows])
}

set.seed(42)
gaps <- replicate(B, gap_of(sample.int(nrow(per_unit), replace = TRUE)))
ci <- interval(gaps, 0.90)
verdict <- if (ci[2] <= 0.05 + 1e-12) "SUPPORTED" else if (ci[1] > 0.05 + 1e-12) "NOT SUPPORTED" else
  "INCONCLUSIVE"
h4a <- tibble(units = nrow(per_unit), trials = sum(per_unit$trials),
              fpr_out = sum(per_unit$flagged_out) / trials, fpr_in = sum(per_unit$flagged_in) / trials,
              delta_fpr = gap_of(seq_len(nrow(per_unit))), lower90 = ci[1], upper90 = ci[2], verdict = verdict)
write_csv(h4a, file.path(results, "h4a_results.csv"))
write_csv(per_unit, file.path(results, "h4a_per_unit.csv"))

# ---- H4b: description only ---------------------------------------------------
visits <- read("H4_visits.csv")
units <- unique(visits$unit_id)
by_unit <- split(visits, factor(visits$unit_id, levels = units))

spearman <- function(x, y) {
  if (length(x) < 3 || n_distinct(x) < 2 || n_distinct(y) < 2) return(NA_real_)
  cor(x, y, method = "spearman")
}

# each unit's own averages taken off; units with one visit drop out
within_unit <- lapply(by_unit, \(v) if (nrow(v) < 2) v[0, ] else
  mutate(v, score = score - mean(score), temperature = temperature - mean(temperature), rh = rh - mean(rh)))

# statistic of the chosen units, with a 95% bootstrap interval over units
described <- function(item, pieces, statistic, n_units) {
  estimate <- if (length(pieces) > 0) statistic(bind_rows(pieces)) else NA_real_
  if (is.na(estimate)) {
    return(tibble(item = item, estimate = NA_real_, lower95 = NA_real_, upper95 = NA_real_,
                  units = n_units, note = "not possible with these visits"))
  }
  set.seed(42)
  draws <- replicate(B, statistic(bind_rows(pieces[sample.int(length(pieces), replace = TRUE)])))
  ci <- interval(draws, 0.95)
  tibble(item = item, estimate = estimate, lower95 = ci[1], upper95 = ci[2], units = n_units, note = "")
}

repeated <- within_unit[sapply(within_unit, nrow) > 0]
ambient <- bind_rows(
  described("temperature, across visits (Spearman)", by_unit, \(v) spearman(v$temperature, v$score), length(by_unit)),
  described("humidity, across visits (Spearman)", by_unit, \(v) spearman(v$rh, v$score), length(by_unit)),
  described("temperature, within units (Spearman)", repeated, \(v) spearman(v$temperature, v$score),
            length(repeated)),
  described("humidity, within units (Spearman)", repeated, \(v) spearman(v$rh, v$score), length(repeated)))

# time of day: units visited in both periods; afternoon median minus morning median
periods <- visits |>
  group_by(unit_id, period) |>
  summarise(score = median(score), .groups = "drop") |>
  pivot_wider(names_from = period, values_from = score)
if (all(c("morning", "afternoon") %in% names(periods))) {
  periods <- periods |> filter(!is.na(morning), !is.na(afternoon)) |> mutate(d = afternoon - morning)
} else {
  periods <- tibble(unit_id = character(), d = numeric())
}
time_of_day <- described("afternoon minus morning (median over units)", split(periods, periods$unit_id),
                         \(v) median(v$d), nrow(periods))

# site: median of the unit medians; units are resampled within each site
unit_medians <- visits |> group_by(site, unit_id) |> summarise(score = median(score), .groups = "drop")
sites <- sort(unique(unit_medians$site))
first <- unit_medians$score[unit_medians$site == sites[1]]
second <- unit_medians$score[unit_medians$site == sites[2]]
set.seed(42)
site_draws <- replicate(B, median(first[sample.int(length(first), replace = TRUE)]) -
                          median(second[sample.int(length(second), replace = TRUE)]))
ci <- interval(site_draws, 0.95)
site <- tibble(item = paste(sites[1], "minus", sites[2]), estimate = median(first) - median(second),
               lower95 = ci[1], upper95 = ci[2], units = nrow(unit_medians), note = "")
site_medians <- unit_medians |>
  group_by(site) |>
  summarise(units = n(), median_score = median(score), .groups = "drop")

h4b <- bind_rows(ambient, time_of_day, site)
write_csv(h4b, file.path(results, "h4b_results.csv"))
write_csv(site_medians, file.path(results, "h4b_sites.csv"))
write_csv(visits, file.path(results, "h4b_visits.csv"))

plot <- visits |>
  pivot_longer(c(temperature, rh), names_to = "variable", values_to = "value") |>
  mutate(variable = recode(variable, temperature = "temperature (deg C)", rh = "relative humidity (%)")) |>
  ggplot(aes(value, score, colour = site)) +
  geom_point() +
  facet_wrap(~variable, scales = "free_x") +
  labs(x = "mean of the visit", y = "median trial score of the visit",
       title = paste("Healthy visit scores,", which, "data"))
ggsave(file.path(results, "h4b_ambient.png"), plot, width = 8, height = 4, dpi = 150)

# ---- report ------------------------------------------------------------------
# warnings from the H2 data check, if any
a1 <- file.path(dirname(tables), "H2", "A1_report.txt")
warns <- character()
if (file.exists(a1)) {
  text <- readLines(a1)
  warns <- text[-seq_len(grep("^warnings: ", text))]
}
heading <- function(name) {
  cat(name, "results,", toupper(which), "data,", format(Sys.time(), "%Y-%m-%d %H:%M"), "\n")
  if (which == "synthetic") cat("MADE-UP DATA: shows only that the scripts run. Not for the paper.\n")
  if (length(warns) > 0) cat("INTERIM: the data have warnings.", warns, sep = "\n")
  cat(readLines(file.path(tables, "H4_info.txt")), sep = "\n")
}
save_report <- function(name, report) {
  options(width = 200)
  text <- capture.output(report())
  writeLines(text, file.path(results, name))
  cat(text, sep = "\n")
}

save_report("h4a_results.txt", function() {
  heading("H4a")
  cat("\nFalse positive rate, unseen units (out) against the final model's own units (in)\n")
  cat("90% bootstrap over units, B =", B, "\n")
  show(h4a)
  cat("\nFlagged trials per unit\n")
  show(per_unit)
  cat("\nH4a (gap of at most 5 percentage points):", verdict, "\n")
})
save_report("h4b_results.txt", function() {
  cat("\n")
  heading("H4b")
  cat("\nDescription only, no pass rule. 95% bootstrap over units, B =", B, "\n")
  cat("Visits:", nrow(visits), " (", sum(visits$period == "morning"), "morning,",
      sum(visits$period == "afternoon"), "afternoon )\n")
  show(h4b)
  cat("\nSites\n")
  show(site_medians)
})
cat("\nSaved in", results, "\n")
