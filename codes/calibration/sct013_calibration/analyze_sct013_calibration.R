# SCT-013-030 calibration against a Lutron CM-6156 clamp meter (10 turns).
# Fits ref = a + b * raw on the loaded levels and checks the pass rules of the sketch.
# Run from the repository root.
library(tidyverse)
library(readxl)

folder <- "calibration/sct013/calibration_20261215"
data <- read_excel(file.path(folder, "sct013_calibration_20261215_analysis_ready.xlsx")) %>%
  select(level, load, reading, ref_A, raw_A, turns)
loaded <- filter(data, level > 0)

# Noise floor from the no-load level.
noise <- data %>% filter(level == 0) %>%
  summarise(n = n(), mean_A = mean(raw_A), sd_A = sd(raw_A), floor_A = mean_A + 3 * sd_A)

# Fit on the three loaded levels.
fit <- lm(ref_A ~ raw_A, data = loaded)
a <- coef(fit)[[1]]; b <- coef(fit)[[2]]
equation <- tibble(a = a, b = b, r2 = summary(fit)$r.squared,
                   b_ci_low = confint(fit)[2, 1], b_ci_high = confint(fit)[2, 2])

# CM-6156 listed accuracy: +/-(1.5 % + 15 digits of 0.1 A) of the display, divided by the turns.
results <- loaded %>%
  mutate(corrected_A = a + b * raw_A,
         err_pct = 100 * (corrected_A - ref_A) / ref_A) %>%
  group_by(level, load) %>%
  summarise(n = n(),
            mean_ref_A = mean(ref_A),
            mean_raw_A = mean(raw_A),
            raw_bias_pct = 100 * (mean(raw_A) - mean(ref_A)) / mean(ref_A),
            corr_mean_err_pct = mean(err_pct),
            corr_max_abs_err_pct = max(abs(err_pct)),
            within_10pct = 100 * mean(abs(err_pct) <= 10),
            sd_raw_pct = 100 * sd(raw_A) / mean(raw_A),
            ref_uncertainty_pct = 100 * (0.015 * mean(ref_A) + 0.15) / mean(ref_A),
            .groups = "drop") %>%
  mutate(pass = within_10pct >= 95 & sd_raw_pct <= 2)

# Leave one level out: fit on two levels, predict the third.
loo <- map_dfr(1:3, function(k) {
  m <- lm(ref_A ~ raw_A, data = filter(loaded, level != k))
  filter(loaded, level == k) %>%
    summarise(level = k, left_out_err_pct = mean(100 * (predict(m, pick(raw_A)) - ref_A) / ref_A))
})

# The 2026-12-14 run (20 turns, about 1.2 A and 6.4 A), for comparison only.
old <- read_csv("calibration/sct013/calibration_20261214/sct013_calibration_20261214_raw.csv",
                show_col_types = FALSE) %>%
  filter(level > 0) %>% group_by(level) %>%
  summarise(mean_ref_A = mean(ref_A), raw_over_ref = mean(raw_A) / mean(ref_A))

cat("Noise floor (no load):\n");  print(as.data.frame(noise), digits = 4)
cat("\nFit: ref = a + b * raw\n"); print(as.data.frame(equation), digits = 5)
cat("\nPer level:\n");            print(as.data.frame(results), digits = 4)
cat("\nLeave-one-level-out mean error (%):\n"); print(as.data.frame(loo), digits = 3)
cat("\n2026-12-14 run (raw / reference):\n");   print(as.data.frame(old), digits = 4)
cat("2026-12-15 run (raw / reference):",
    paste(round(results$mean_raw_A / results$mean_ref_A, 3), collapse = ", "), "\n")

write_csv(equation, file.path(folder, "sct013_equation_20261215.csv"))
write_csv(results, file.path(folder, "sct013_level_results_20261215.csv"))
write_csv(noise, file.path(folder, "sct013_noise_floor_20261215.csv"))

# Figure: the fit (top) and each reading's error after correction (bottom).
points <- loaded %>%
  mutate(Load = factor(level, levels = 1:3, labels = unique(loaded$load)),
         error_pct = 100 * (a + b * raw_A - ref_A) / ref_A)

fit_plot <- ggplot(points, aes(raw_A, ref_A)) +
  geom_abline(linetype = "dashed", colour = "grey50") +
  geom_smooth(method = "lm", formula = y ~ x, colour = "black", linewidth = 0.6) +
  geom_point(aes(colour = Load), size = 2, alpha = 0.8) +
  annotate("text", x = -Inf, y = Inf, hjust = -0.08, vjust = 1.4, size = 3.2,
           label = sprintf("y = %.3f + %.4f x\nR² = %.4f", a, b, summary(fit)$r.squared)) +
  labs(title = "SCT-013-030 vs CM-6156 (dashed line: 1:1)",
       x = "Node reading (A)", y = "Reference (A)") +
  theme_bw()

error_plot <- ggplot(points, aes(reading, error_pct, colour = Load)) +
  geom_hline(yintercept = 0, colour = "grey50") +
  geom_hline(yintercept = c(-10, 10), linetype = "dashed", colour = "red") +
  geom_point(size = 1.5, alpha = 0.8) +
  coord_cartesian(ylim = c(-11, 11)) +
  labs(title = "Error after correction (dashed lines: ±10 % limit)",
       x = "Reading number", y = "Corrected - reference (%)") +
  theme_bw()

png(file.path(folder, "sct013_calibration_20261215.png"),
    width = 8, height = 7.5, units = "in", res = 200)
grid::grid.newpage()
grid::pushViewport(grid::viewport(layout = grid::grid.layout(2, 1, heights = grid::unit(c(1.15, 1), "null"))))
print(fit_plot, vp = grid::viewport(layout.pos.row = 1, layout.pos.col = 1))
print(error_plot, vp = grid::viewport(layout.pos.row = 2, layout.pos.col = 1))
invisible(dev.off())
