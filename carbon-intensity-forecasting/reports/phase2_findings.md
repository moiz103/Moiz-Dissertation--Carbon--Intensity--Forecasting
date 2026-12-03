# Phase 2: exploratory analysis and features

All numbers come from `reports/eda_summary.json`, produced by `python -m src.eda`. Figures are in `reports/figures/`.

## Long-term context (Figures 1 and 2)

- Annual mean intensity in the NESO historic file fell from 444.8 gCO2/kWh in 2009 to 355.9 in 2015, 168.0 in 2020 and 126.9 in 2025.
- Coal went from 30.0% of generation in 2009 to 0.0% in 2025, and wind rose from 1.3% to 29.7%. Imports grew to 15.2% in 2025.
- NESO reports biomass separately only from 2017; before that it sits inside "Other".

## Study period, 2022 to 2026 (Figure 3)

- Yearly mean of the target: 182.8 (2022), 152.1 (2023), 125.2 (2024), 129.2 (2025), 121.6 (2026 to mid-October).
- The level drifts downwards, so models need recent history and must be tested on later periods than they were trained on.

## Daily and weekly patterns (Figures 4 to 6)

- There are two daily peaks: morning and early evening. The evening peak is the highest in every season (Winter 16:30, Autumn 18:00, Spring 19:30, Summer 20:30 local time).
- In spring and summer, the cleanest time is 13:00 local time (solar). In autumn and winter it is about 03:00 (overnight low demand).
- Weekdays are on average 24.9 g higher than weekends.
- Seasonal means are close together (Spring 138.8 to Winter 147.7), so the daily cycle and the weather matter more than the season itself.

## Weather drivers (Figure 7)

- Correlation with the target: wind power proxy -0.616, offshore wind speed -0.596, daytime solar radiation -0.301, temperature -0.123.
- The wind-to-intensity relationship is non-linear: intensity falls fast up to about 12 to 15 m/s and then flattens. This matches the turbine power curve and supports the cubic wind power proxy feature.

## Persistence and stationarity (Figure 8)

- Autocorrelation: 0.982 at 1 hour, 0.757 at 6 hours, 0.646 at 24 hours, 0.469 at 48 hours, 0.359 at 7 days. The bumps at every whole day confirm the daily seasonality.
- ADF rejects a unit root (stat -25.72, p < 0.001), but KPSS on daily means rejects level stationarity (stat 3.118, p = 0.01). Together these point to a stationary short-run process around a drifting level, which supports a seasonal model with differencing or a trend term for SARIMAX.

## Day-ahead weather forecast error

The mean absolute difference between the genuine day-ahead forecasts and the short-range forecasts (March 2024 onwards):

| Variable | 1 day earlier | 2 days earlier |
|---|---|---|
| Offshore wind (m/s) | 0.72 | 0.96 |
| Onshore wind (m/s) | 1.04 | 1.25 |
| Solar radiation (W/m2) | 22.58 | 32.17 |
| Temperature (C) | 0.69 | 0.94 |

Weather inputs get noisier with lead time, so models trained on short-range weather should be tested with day-ahead weather to measure how much accuracy is lost in real operation.

## Feature table design

- One row per (issue time, target half-hour). Forecasts are issued daily at 12:00 UTC for the next 96 half-hours (0.5 to 48 hours ahead).
- Short-range table: 1,741 issue days (9 Jan 2022 to 15 Oct 2026), 167,136 rows, no missing values.
- Day-ahead table: 956 issue days (4 Mar 2024 to 15 Oct 2026), 91,776 rows. 216 rows (0.24%) miss some weather values; tree models handle this directly.
- Features: horizon, calendar in UK local time (hour, weekday, weekend, bank holiday, season encodings), target lags known at issue time (last value, 3 h and 24 h means, same time 48 h and 7 days before, same-time mean over days 2 to 7), the fuel shares at issue time, and weather at the target time (aggregated wind, wind power proxy, solar, cloud and temperature, plus wind and radiation per site).
- Unit tests prove that no lag or fuel share feature comes from after the issue time, and that the day-ahead table uses the 1-day-earlier weather run for horizons up to 24 hours and the 2-day-earlier run beyond that.
- Most correlated features overall: wind power proxy (-0.615), offshore wind (-0.595), last value (0.589), 3 h mean (0.583), gas share at issue (0.574).
- At 1 hour ahead the last value dominates (r = 0.995). By 48 hours it falls to 0.517, level with the 48 h lag, so weather has to carry most of the skill at longer horizons.
