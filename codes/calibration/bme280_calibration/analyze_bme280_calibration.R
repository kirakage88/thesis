# BME280 calibration, proposal draft Section 3.1.9.2.
# Reads the analysis-ready workbook and fits ref = a + b * raw for temperature and RH.
# Run from the repository root.
library(tidyverse)
library(readxl)

folder <- "calibration/bme280/calibration_20261215_classroom"
data <- read_excel(file.path(folder, "bme280_calibration_20261215_analysis_ready.xlsx"))

long <- bind_rows(
  data %>% transmute(channel = "Temperature", level, reading, ref = ref_T_C, raw = raw_T_C),
  data %>% transmute(channel = "Humidity", level, reading, ref = ref_RH, raw = raw_RH))

limits <- tibble(channel = c("Temperature", "Humidity"),
                 tolerance = c(0.5, 3), max_sd = c(0.3, 2), min_span = c(5, 15))

analyze <- function(d) {
  equations <- d %>%
    group_by(channel) %>%
    group_modify(~ {
      m <- lm(ref ~ raw, data = .x)
      tibble(a = coef(m)[1], b = coef(m)[2], r2 = summary(m)$r.squared)
    }) %>%
    ungroup()

  results <- d %>%
    left_join(equations, by = "channel") %>%
    left_join(limits, by = "channel") %>%
    mutate(error = a + b * raw - ref) %>%
    group_by(channel, level) %>%
    summarise(n = n(),
              mean_ref = mean(ref),
              mean_error_raw = mean(raw - ref),
              corr_MAE = mean(abs(error)),
              corr_max_err = max(abs(error)),
              sd_diff = sd(raw - ref),
              within_pct = 100 * mean(abs(error) <= tolerance),
              pass = within_pct >= 95 & sd_diff <= first(max_sd),
              .groups = "drop")

  span <- results %>%
    group_by(channel) %>%
    summarise(span = max(mean_ref) - min(mean_ref), all_levels_pass = all(pass)) %>%
    left_join(limits, by = "channel") %>%
    mutate(pass = all_levels_pass & span >= min_span) %>%
    select(channel, span, min_span, all_levels_pass, pass)

  list(equations = equations, results = results, overall = span)
}

show <- function(x) walk(x, ~ print(as.data.frame(.x), digits = 5))

cat("=== As recorded ===\n")
recorded <- analyze(long)
show(recorded)

# Sensitivity only: level 2 reading 25 reference temperature 32.30 read as 33.30.
cat("\n=== If level 2 reading 25 is 33.30 (not yet confirmed) ===\n")
show(analyze(long %>%
  mutate(ref = if_else(channel == "Temperature" & level == 2 & reading == 25, 33.3, ref))))

write_csv(recorded$equations, file.path(folder, "bme280_equations_20261215.csv"))
write_csv(recorded$results, file.path(folder, "bme280_level_results_20261215.csv"))

# Figure: each reading's error after correction, dashed lines = tolerance.
points <- long %>%
  left_join(recorded$equations, by = "channel") %>%
  left_join(limits, by = "channel") %>%
  mutate(error = a + b * raw - ref,
         Location = factor(level, levels = 1:3,
                           labels = c("Conditioned room", "Canteen 10:30 AM", "Classroom midday")))

error_plot <- ggplot(points, aes(reading, error, colour = Location)) +
  geom_hline(yintercept = 0, colour = "grey50") +
  geom_hline(aes(yintercept = tolerance), linetype = "dashed", colour = "red") +
  geom_hline(aes(yintercept = -tolerance), linetype = "dashed", colour = "red") +
  geom_point(size = 1.5, alpha = 0.8) +
  facet_wrap(~ channel, scales = "free_y", ncol = 1) +
  labs(title = "BME280 error after correction (dashed lines: tolerance)",
       x = "Reading number", y = "Corrected - reference (°C or %RH)") +
  theme_bw()

ggsave(file.path(folder, "bme280_calibration_20261215.png"), error_plot,
       width = 8, height = 6, dpi = 200)
