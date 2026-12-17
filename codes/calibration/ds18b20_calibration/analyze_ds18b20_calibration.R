# DS18B20 calibration, proposal draft Section 3.1.9.1.
# Reads the analysis-ready workbook and fits T_ref = a + b * T_raw for each probe.
# Run from the repository root.
library(tidyverse)
library(readxl)

folder <- "calibration/ds18b20/calibration_20261214"
data <- read_excel(file.path(folder, "ds18b20_calibration_20261214_analysis_ready.xlsx")) %>%
  select(level, reading, ref_C, A_raw_C, B_raw_C, C_raw_C) %>%
  pivot_longer(A_raw_C:C_raw_C, names_to = "probe", values_to = "raw_C") %>%
  mutate(probe = str_sub(probe, 1, 1))

models <- map(split(data, data$probe), ~ lm(ref_C ~ raw_C, data = .x))

equations <- imap_dfr(models, ~ tibble(
  probe = .y, a = coef(.x)[1], b = coef(.x)[2],
  r2 = summary(.x)$r.squared, p_slope = summary(.x)$coefficients[2, 4]))

results <- data %>%
  left_join(equations, by = "probe") %>%
  mutate(corrected_C = a + b * raw_C) %>%
  group_by(probe, level) %>%
  summarise(n = n(),
            mean_ref = mean(ref_C),
            mean_raw = mean(raw_C),
            raw_MAE = mean(abs(raw_C - ref_C)),
            corr_MAE = mean(abs(corrected_C - ref_C)),
            corr_max_err = max(abs(corrected_C - ref_C)),
            sd_diff = sd(raw_C - ref_C),
            within_1C_pct = 100 * mean(abs(corrected_C - ref_C) <= 1),
            .groups = "drop") %>%
  mutate(pass = within_1C_pct >= 95 & sd_diff <= 0.2)

print(as.data.frame(equations), digits = 7)
print(as.data.frame(results), digits = 3)
write_csv(equations, file.path(folder, "ds18b20_equations_20261214.csv"))
write_csv(results, file.path(folder, "ds18b20_level_results_20261214.csv"))

# Figure: the fit (top) and each reading's error after correction (bottom).
points <- data %>%
  left_join(equations, by = "probe") %>%
  mutate(error_C = a + b * raw_C - ref_C,
         Level = factor(level, levels = 1:3, labels = c("Ice", "Normal", "Hot")),
         Probe = paste("Probe", probe))

labels <- equations %>%
  mutate(Probe = paste("Probe", probe),
         text = sprintf("y = %.3f + %.3f x\nR² = %.5f", a, b, r2))

fit_plot <- ggplot(points, aes(raw_C, ref_C)) +
  geom_abline(linetype = "dashed", colour = "grey50") +
  geom_smooth(method = "lm", formula = y ~ x, colour = "black", linewidth = 0.6) +
  geom_point(aes(colour = Level), size = 2, alpha = 0.8) +
  geom_text(data = labels, aes(x = -Inf, y = Inf, label = text),
            hjust = -0.08, vjust = 1.3, size = 3) +
  facet_wrap(~ Probe) +
  labs(title = "DS18B20 probes vs RS PRO RS52 (dashed line: 1:1)",
       x = "Probe raw reading (°C)", y = "Reference (°C)") +
  theme_bw()

error_plot <- ggplot(points, aes(reading, error_C, colour = Level)) +
  geom_hline(yintercept = 0, colour = "grey50") +
  geom_hline(yintercept = c(-1, 1), linetype = "dashed", colour = "red") +
  geom_point(size = 1.5, alpha = 0.8) +
  facet_wrap(~ Probe) +
  coord_cartesian(ylim = c(-1.1, 1.1)) +
  labs(title = "Error after correction (dashed lines: ±1.0 °C limit)",
       x = "Reading number", y = "Corrected - reference (°C)") +
  theme_bw()

png(file.path(folder, "ds18b20_calibration_20261214.png"),
    width = 9, height = 7.5, units = "in", res = 200)
grid::grid.newpage()
grid::pushViewport(grid::viewport(layout = grid::grid.layout(2, 1, heights = grid::unit(c(1.15, 1), "null"))))
print(fit_plot, vp = grid::viewport(layout.pos.row = 1, layout.pos.col = 1))
print(error_plot, vp = grid::viewport(layout.pos.row = 2, layout.pos.col = 1))
invisible(dev.off())
