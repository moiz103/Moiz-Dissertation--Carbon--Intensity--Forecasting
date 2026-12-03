# Phase 4: test-year evaluation

All numbers come from `reports/phase4_results.json` (`python -m src.backtest` then `python -m src.evaluate`).

## Design

- Test year: forecasts issued daily at 12:00 UTC from 16 Oct 2025 to 15 Oct 2026 (365 days). No test data was used for tuning.
- Rolling origin with an expanding window: four quarterly folds (starting 16 Oct, 16 Jan, 16 Apr and 16 Jul). Before each fold every model was refitted on all data before the fold start, with the Phase 3 settings kept fixed (XGBoost 526 trees, LSTM 11 epochs, SARIMAX order (3,0,0) re-estimated on the latest 8 weeks).
- Each fold was forecast twice: with short-range weather (the inputs the models were trained on) and with genuine day-ahead weather (the forecast runs from 1 day earlier for horizons up to 24 h and 2 days earlier beyond). The day-ahead result is the realistic operational one.
- Scored on 35,038 half-hours with a genuine API value and a forecast from every model.

## Accuracy (gCO2/kWh)

| Model | MAE short-range | MAE day-ahead | RMSE day-ahead | MAPE day-ahead (%) |
|---|---|---|---|---|
| Seasonal naive | 53.60 | 53.60 | 67.66 | 54.26 |
| Daily naive | 48.25 | 48.25 | 61.97 | 48.95 |
| SARIMAX | 38.49 | 38.53 | 49.51 | 39.91 |
| **XGBoost** | **19.86** | **20.88** | **26.86** | **20.65** |
| LSTM | 21.28 | 22.37 | 29.91 | 22.53 |
| NESO archived (short-range reference) | 10.01 | 10.01 | 14.47 | 9.63 |

MAE by horizon with day-ahead weather:

| Model | 0 to 6 h | 6 to 12 h | 12 to 24 h | 24 to 36 h | 36 to 48 h |
|---|---|---|---|---|---|
| Daily naive | 45.25 | 49.39 | 49.16 | 47.33 | 49.20 |
| SARIMAX | 15.08 | 35.02 | 39.14 | 43.97 | 45.96 |
| XGBoost | 16.64 | 21.47 | **21.01** | **20.69** | **22.75** |
| LSTM | **13.94** | **20.33** | 22.71 | 23.91 | 25.72 |

MAE by quarter with day-ahead weather: XGBoost 23.39, 18.87, 21.69, 19.53; LSTM 25.33, 19.48, 24.52, 20.10. XGBoost has the lowest MAE in every quarter.

## Significance (Diebold-Mariano on daily mean absolute errors, 365 days)

| Comparison (day-ahead weather) | Mean difference | DM statistic | p-value |
|---|---|---|---|
| XGBoost vs LSTM | -1.49 | -2.40 | 0.017 |
| XGBoost vs SARIMAX | -17.66 | -14.06 | < 0.001 |
| LSTM vs SARIMAX | -16.16 | -11.70 | < 0.001 |
| XGBoost vs daily naive | -27.38 | -15.77 | < 0.001 |
| LSTM vs daily naive | -25.88 | -13.65 | < 0.001 |
| SARIMAX vs daily naive | -9.72 | -6.01 | < 0.001 |
| XGBoost short-range vs day-ahead weather | -1.02 | -4.18 | < 0.001 |
| LSTM short-range vs day-ahead weather | -1.09 | -3.79 | < 0.001 |

Every ranking is significant at 5%. XGBoost beats the LSTM overall (p = 0.017), even though the LSTM is better in the first 12 hours.

## Cost of real day-ahead weather

Swapping short-range for genuine day-ahead weather costs about 1 gCO2/kWh of MAE (XGBoost 19.86 to 20.88, +5.1%; LSTM 21.28 to 22.37, +5.1%). The cost is small but statistically significant. SARIMAX barely changes because its three linear weather terms carry little of its skill.

## Decision value: scheduling a 3 hour EV charge (day-ahead weather)

For each test day a 3 hour charge (7.4 kW, 22.2 kWh) is placed in the cleanest window according to each forecast, then scored with the actual intensity. "Fixed start" charges as soon as the car is plugged in. "Perfect foresight" knows the actual future.

All times are UK local time. The overnight window runs from 18:00 on the day the forecast is issued to 07:00 the next morning (13 hours). The daytime window runs from 09:00 to 17:00 on the day after the issue day; it starts and ends on that same day, so it is 8 hours long and does not cross midnight. For example, for a forecast issued on a Monday, the overnight window is Monday 18:00 to Tuesday 07:00, and the daytime window is Tuesday 09:00 to 17:00.

| Strategy | Overnight (18:00 to 07:00 next morning) mean intensity | Capture of possible saving | Daytime (09:00 to 17:00 on the day after issue) mean intensity | Capture |
|---|---|---|---|---|
| Fixed start | 149.31 | 0% | 106.08 | 0% |
| Daily naive | 117.48 | 72.0% | 101.95 | 46.1% |
| SARIMAX | 113.83 | 80.3% | 99.95 | 68.4% |
| XGBoost | 110.25 | 88.4% | 100.33 | 64.1% |
| LSTM | 110.25 | 88.4% | 99.84 | 69.6% |
| NESO archived (short-range reference) | 108.06 | 93.4% | 98.95 | 79.6% |
| Perfect foresight | 105.13 | 100% | 97.12 | 100% |

- Overnight, scheduling with XGBoost or the LSTM cuts the carbon of the charge by 26.2% compared with charging at plug-in, about 317 kg CO2 a year for one car charging daily. That is 88% of what perfect foresight could achieve.
- XGBoost and the LSTM have the same overnight mean by coincidence: they chose different start times on 78% of nights.
- Daytime windows offer much less to gain (perfect foresight saves only 8.5%), and there SARIMAX and the LSTM do slightly better than XGBoost despite their higher MAE. Lower average error does not automatically mean better scheduling, because scheduling only needs the forecast to rank the hours correctly. This answers research question 3: accuracy gains turn into carbon savings, but not one for one.

## Explainability (SHAP on XGBoost, Q4 fold, 8,832 forecasts, day-ahead weather)

- Most important features (mean |SHAP|, gCO2/kWh): wind power proxy 15.5, same-time mean over the previous 2 to 7 days 10.3, last 3 h mean 8.0, offshore wind 7.5, season (doy_cos) 6.5, Irish Sea wind 6.3, day of week 6.2.
- By group, the wind forecast carries 29 to 35% of the total |SHAP| at every horizon, recent intensity about 19 to 22%, and calendar about 23%. Solar matters most within 6 hours (13.1%).
- Physical plausibility checks: the wind power proxy and its SHAP value correlate at -0.957 (more wind, lower forecast), solar radiation at -0.963 (more sun, lower forecast), and the last observed intensity at +0.905. The wind dependence plot reproduces the turbine power-curve shape: the effect falls almost linearly from +30 to -25 gCO2/kWh and flattens above a proxy of about 0.7, the rated region.
- Waterfall example (issued 24 Jul 2026, 24 h ahead): strong forecast wind (-17.9), a clean previous week (-13.9) and high solar radiation (-11.7) pull the forecast down from the average of 144.7 to 33.9.

## Limitations to discuss

- The NESO archived forecast is revised as delivery approaches, so it is a short-range reference, not a day-ahead competitor.
- Weather model run publication delays (a few hours) are not modelled, so the day-ahead weather is very slightly optimistic.
- Hyperparameters were fixed after the validation year; regular re-tuning might help in later quarters.
- The XGBoost model is one global model for all horizons, which is why it is weaker than SARIMAX and the LSTM in the first couple of hours. A hybrid that uses the LSTM up to about 12 hours and XGBoost beyond would beat both, which is a clear option for future work.
