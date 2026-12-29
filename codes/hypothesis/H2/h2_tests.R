# H2 tests, called by h2.py:
#   Rscript h2_tests.R <wilcoxon|auc|verdict|h2b> <real|synthetic> <data folder> <results folder>

suppressPackageStartupMessages(library(tidyverse))

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 4) stop("Arguments: step, data set, data folder, results folder")
step <- args[1]
which <- args[2]
tables <- args[3]
results <- args[4]

B <- 2000

read <- function(folder, name) {
  path <- file.path(folder, name)
  if (!file.exists(path)) stop(name, " is missing. Run the earlier steps of h2.py first.")
  read_csv(path, show_col_types = FALSE)
}

show <- function(x) print(as.data.frame(x |> mutate(across(where(is.double), \(v) signif(v, 3)))), row.names = FALSE)

# one row per injected trial and model; the score_ columns name the models (4, or 8 in combined/)
long_scores <- function() {
  wide <- read(tables, "C_injected_scores.csv")
  models <- str_remove(str_subset(names(wide), "^score_"), "^score_")
  wide |>
    pivot_longer(starts_with("score_"), names_to = "model", values_to = "score", names_prefix = "score_") |>
    mutate(model = factor(model, levels = models))
}

# Mann-Whitney U / (n_post * n_pre)
auc_of <- function(score, post) {
  n1 <- sum(post)
  n0 <- length(post) - n1
  (sum(rank(score)[post]) - n1 * (n1 + 1) / 2) / (n1 * n0)
}

# one row per unit, fault and pair_id with both scores
pairs_of <- function(x) {
  x |>
    filter(phase %in% c("pre", "post"), !is.na(pair_id)) |>
    select(model, unit_id, fault_type, pair_id, phase, score) |>
    pivot_wider(names_from = phase, values_from = score) |>
    filter(!is.na(pre), !is.na(post))
}

# ---- D2: paired one-sided Wilcoxon, units pooled, Holm over models x 3 faults ---
signed_rank <- function(d) {
  rough <- any(d == 0) || anyDuplicated(abs(d)) > 0
  p <- if (all(d == 0)) 1 else
    suppressWarnings(wilcox.test(d, alternative = "greater", exact = !rough)$p.value)
  tibble(p = p, method = if (rough) "approximate (ties or zeros)" else "exact")
}

rank_biserial <- function(d) {
  d <- d[d != 0]
  if (length(d) == 0) return(0)
  r <- rank(abs(d))
  sum(r * sign(d)) / sum(r)
}

if (step == "wilcoxon") {
  pairs <- pairs_of(long_scores()) |> mutate(d = post - pre)
  tests <- 3 * nlevels(pairs$model)
  by_unit <- pairs |>
    group_by(model, fault_type, unit_id) |>
    summarise(median_d = median(d), .groups = "drop") |>
    pivot_wider(names_from = unit_id, values_from = median_d, names_prefix = "median_d_")
  w <- pairs |>
    group_by(model, fault_type) |>
    summarise(n = n(), median_pre = median(pre), median_post = median(post), median_d = median(d),
              effect_size = rank_biserial(d), signed_rank(d), .groups = "drop") |>
    mutate(p_holm = p.adjust(p, "holm", n = tests)) |>
    left_join(by_unit, by = c("model", "fault_type"))
  write_csv(w, file.path(results, "h2a_wilcoxon.csv"))
  cat("\nWilcoxon, post - pre, units pooled (Holm over", tests, ")\n")
  show(w)
}

# ---- D3: AUC, 95% bootstrap over units ---------------------------------------
if (step == "auc") {
  x <- long_scores() |> filter(phase %in% c("pre", "post"))
  models <- levels(x$model)
  units <- sort(unique(x$unit_id))
  by_model <- split(x, x$model)
  blocks <- lapply(by_model, \(m) split(m, m$unit_id))
  pooled <- sapply(by_model, \(m) auc_of(m$score, m$phase == "post"))

  set.seed(42)
  draws <- t(replicate(B, {
    pick <- sample(units, length(units), replace = TRUE)
    sapply(models, \(name) {
      m <- bind_rows(blocks[[name]][pick])
      auc_of(m$score, m$phase == "post")
    })
  }))
  interval <- apply(draws, 2, quantile, probs = c(0.025, 0.975))

  table <- tibble(model = models, unit_id = "pooled", auc = pooled[models],
                  lower95 = interval[1, models], upper95 = interval[2, models])
  per_unit <- x |>
    group_by(model, unit_id) |>
    summarise(auc = auc_of(score, phase == "post"), .groups = "drop") |>
    mutate(model = as.character(model))
  write_csv(bind_rows(table, per_unit), file.path(results, "h2a_auc.csv"))

  order <- models[order(pooled[models], decreasing = TRUE)]
  lead <- draws[, order[1]] - draws[, order[2]]
  gap <- tibble(best = order[1], runner_up = order[2], difference = pooled[[order[1]]] - pooled[[order[2]]],
                lower95 = quantile(lead, 0.025), upper95 = quantile(lead, 0.975),
                single_best = quantile(lead, 0.025) > 0)
  write_csv(gap, file.path(results, "h2a_auc_gap.csv"))

  # Best threshold on the ROC curve (Youden: share of post flagged minus share of pre flagged), and where it
  # falls among the healthy held-out trial scores. DESCRIPTIVE ONLY: it is chosen with the fault trials, so it
  # must not replace the line of H2a, which comes from healthy data alone (95th percentile).
  healthy_of <- function(label) {
    if (!str_detect(label, "_(fixed|tuned)$")) return(read(tables, paste0("C_", label, "_healthy_scores.csv"))$score)
    folder <- file.path(dirname(tables), if (str_ends(label, "_fixed")) "original" else "short")
    read(folder, paste0("C_", str_remove(label, "_(fixed|tuned)$"), "_healthy_scores.csv"))$score
  }
  lines <- read(results, "h2a_summary.csv")
  best_threshold <- function(label) {
    m <- by_model[[label]]
    post <- m$score[m$phase == "post"]
    pre <- m$score[m$phase == "pre"]
    values <- sort(unique(m$score))
    cuts <- (head(values, -1) + tail(values, -1)) / 2
    j <- sapply(cuts, \(t) mean(post > t) - mean(pre > t))
    t <- max(cuts[j >= max(j) - 1e-12])  # a tie goes to the highest, which flags fewer healthy trials
    healthy <- healthy_of(label)
    tau95 <- lines$tau95[lines$model == label]
    tibble(model = label, auc = pooled[[label]], best_auc = label == order[1],
           threshold = t, percentile = 100 * mean(healthy <= t), tpr = mean(post > t), pre_share = mean(pre > t),
           healthy_share = mean(healthy > t),
           tau95 = tau95, tpr95 = mean(post > tau95), pre_share95 = mean(pre > tau95))
  }
  thresholds <- bind_rows(lapply(models, best_threshold))
  write_csv(thresholds, file.path(results, "h2a_auc_threshold.csv"))

  cat("\nAUC, pre against post, 95% bootstrap over", length(units), "units, B =", B, "\n")
  show(table)
  cat("\nPer unit\n")
  show(per_unit |> pivot_wider(names_from = unit_id, values_from = auc))
  cat("\nBest against runner-up\n")
  show(gap)
  cat("\nBest threshold on the ROC curve (descriptive; chosen with the fault trials, not the H2a line)\n")
  show(thresholds)
}

# ---- D4: verdict ------------------------------------------------------------
if (step == "verdict") {
  summary <- read(results, "h2a_summary.csv")
  w <- read(results, "h2a_wilcoxon.csv")
  auc <- read(results, "h2a_auc.csv") |> filter(unit_id == "pooled") |> select(model, auc, lower95, upper95)
  gap <- read(results, "h2a_auc_gap.csv")
  per_unit <- read(results, "h2a_per_unit.csv")
  ambient <- read(results, "h2a_ambient.csv")
  a1 <- readLines(file.path(dirname(tables), "A1_report.txt"))
  warns <- a1[-seq_len(grep("^warnings: ", a1))]  # only the lines listed under "warnings: n"

  verdict <- summary |>
    left_join(w |> group_by(model) |> summarise(faults_significant = sum(p_holm < 0.05)), by = "model") |>
    left_join(auc, by = "model") |>
    mutate(passes = faults_significant >= 1 & tpr95 >= 0.80 & fpr95 <= 0.15) |>
    select(model, faults_significant, tpr95, fpr95, tpr85, fpr85, pre_share95, auc, lower95, upper95, passes) |>
    arrange(desc(auc))

  report <- function() {
    options(width = 200)
    cat("H2a results,", toupper(which), "data,", format(Sys.time(), "%Y-%m-%d %H:%M"), "\n")
    if (which == "synthetic") cat("MADE-UP DATA: shows only that the scripts run. Not for the paper.\n")
    if (length(warns) > 0) cat("INTERIM: the data have warnings.", warns, sep = "\n")
    cat("\n")
    show(verdict)
    cat("\nPer injected unit (more than 15% of pre trials above the line: TPR not due to the fault alone)\n")
    show(per_unit)
    cat("\nAmbient conditions of the injected units against the healthy range\n")
    show(ambient)
    cat("\nHighest AUC:", gap$best,
        if (gap$single_best) "(single best model)" else paste("(tied with", gap$runner_up, "and possibly others)"),
        "\nH2a:", if (any(verdict$passes))
          paste("SUPPORTED by", paste(verdict$model[verdict$passes], collapse = ", ")) else "NOT SUPPORTED", "\n")
    if (any(verdict$passes) && !gap$best %in% verdict$model[verdict$passes])
      cat("The highest-AUC model is not one that passes: report both.\n")
  }
  text <- capture.output(report())
  writeLines(text, file.path(results, "h2a_results.txt"))
  cat(text, sep = "\n")
  cat("\nSaved in", results, "\n")
}

# ---- E3: H2b, PCA against all features ---------------------------------------
if (step == "h2b") {
  info <- readLines(file.path(tables, "E2_winner.txt"))
  label <- info[1]  # the winner as it is named in the scores, for example gmm_tuned
  name <- info[3]   # its model
  folder <- info[4] # where its rates and PCA scores are
  full <- long_scores() |> filter(model == label) |> pairs_of()
  pca <- read(folder, paste0("E2_", name, "_injected_scores.csv")) |> mutate(model = "pca") |> pairs_of()
  both <- inner_join(full, pca, by = c("unit_id", "fault_type", "pair_id"), suffix = c("_full", "_pca"))

  auc_pairs <- function(rows, version) {
    score <- c(both[[paste0("pre_", version)]][rows], both[[paste0("post_", version)]][rows])
    auc_of(score, rep(c(FALSE, TRUE), each = length(rows)))
  }
  every <- seq_len(nrow(both))
  auc_full <- auc_pairs(every, "full")
  auc_pca <- auc_pairs(every, "pca")

  groups <- split(every, paste(both$unit_id, both$fault_type))
  set.seed(42)
  delta <- replicate(B, {
    rows <- unlist(lapply(groups, \(g) g[sample.int(length(g), replace = TRUE)]), use.names = FALSE)
    auc_pairs(rows, "pca") - auc_pairs(rows, "full")
  })
  lower <- unname(quantile(delta, 0.05))
  upper <- unname(quantile(delta, 0.95))
  verdict <- if (lower > -0.03) "SUPPORTED" else if (upper < -0.03) "NOT SUPPORTED" else "INCONCLUSIVE"

  rates <- bind_rows(read(folder, paste0("C_", name, "_rates.csv")) |> mutate(version = "full"),
                     read(folder, paste0("E2_", name, "_rates.csv")) |> mutate(version = "pca")) |>
    select(version, tpr95, fpr95, tpr85, fpr85)
  out <- tibble(model = label, components = as.integer(info[2]), pairs = nrow(both), auc_full = auc_full,
                auc_pca = auc_pca, delta_auc = auc_pca - auc_full, lower90 = lower, upper90 = upper,
                verdict = verdict)
  write_csv(out, file.path(results, "h2b_results.csv"))

  report <- function() {
    options(width = 200)
    cat("H2b results,", toupper(which), "data,", format(Sys.time(), "%Y-%m-%d %H:%M"), "\n")
    if (which == "synthetic") cat("MADE-UP DATA: shows only that the scripts run. Not for the paper.\n")
    cat("\n")
    show(out)
    cat("\nTPR and FPR (descriptive)\n")
    show(rates)
    cat("\nH2b (non-inferiority margin 0.03):", verdict, "\n")
  }
  text <- capture.output(report())
  writeLines(text, file.path(results, "h2b_results.txt"))
  cat(text, sep = "\n")
  cat("\nSaved in", results, "\n")
}
