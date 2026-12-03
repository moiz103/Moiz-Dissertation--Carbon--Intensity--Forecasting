# Phase 1 data quality report

Generated: 2026-10-18 17:44 UTC

| Check | Result |
|---|---|
| period | ["2022-01-01 00:00:00+00:00", "2026-10-17 23:00:00+00:00"] |
| rows | 84047 |
| missing_timestamps | 0 |
| duplicate_timestamps | 0 |
| target_summary | {"count": 84047, "mean": 143.0, "std": 64.3, "min": 14.0, "max": 322.0, "median": 139.0} |
| target_out_of_range | 0 |
| target_sudden_jumps_gt100 | 0 |
| target_source_counts | {"api": 83861, "fuel_mix": 173, "glitch_interpolated": 8, "interpolated": 5} |
| target_vs_fuel_mix | {"best_lag_steps": 0, "corr_at_lag0": 0.9927, "mae": 6.01} |
| neso_file_vs_api_mae_by_year | {"2022": 4.52, "2023": 5.05, "2024": 3.46, "2025": 5.85, "2026": 21.33} |
| neso_archived_forecast_mae | 9.79 |
| missing_pct_by_group | {"target": 0.0, "carbon_api": 0.204, "weather_short_range": 0.0, "weather_day_ahead": 45.251} |
| weather_day_ahead_available_from | 2024-03-01 00:00:00+00:00 |
| weather_day_ahead_missing_pct_within_coverage | 0.243 |
