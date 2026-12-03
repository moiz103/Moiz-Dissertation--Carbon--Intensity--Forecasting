# Phase 3: models and validation results

Training period: forecasts issued 9 Jan 2022 to 15 Oct 2024 (issued at 00:00, 06:00, 12:00 and 18:00 UTC, 4,044 issues).
Validation period: forecasts issued daily at 12:00 UTC from 16 Oct 2024 to 15 Oct 2025 (364 issues).
Weather inputs: short-range archived forecasts. Scored only on genuine API values where every model produced a forecast (34,848 half-hours).

## Overall validation scores

| Model | MAE | RMSE | MAPE (%) |
|---|---|---|---|
| Seasonal naive (same time last week) | 56.33 | 72.27 | 53.04 |
| Daily naive (same time 48 h before) | 50.18 | 63.88 | 45.11 |
| SARIMAX (harmonic regression, ARMA(3,0,0) errors) | 38.50 | 48.70 | 33.32 |
| XGBoost | **20.70** | **26.79** | 19.20 |
| LSTM (sequence to sequence) | 20.84 | 27.87 | **18.76** |
| NESO archived forecast (short-range reference, not a day-ahead competitor) | 9.27 | 12.85 | 8.10 |

## MAE by horizon (gCO2/kWh)

| Model | 0 to 6 h | 6 to 12 h | 12 to 24 h | 24 to 36 h | 36 to 48 h |
|---|---|---|---|---|---|
| Seasonal naive | 52.65 | 61.10 | 55.81 | 56.85 | 55.79 |
| Daily naive | 46.67 | 53.46 | 50.36 | 49.92 | 50.36 |
| SARIMAX | 16.27 | 34.81 | 38.03 | 44.83 | 45.61 |
| XGBoost | 17.49 | 20.87 | 21.18 | 20.35 | 22.11 |
| LSTM | **13.27** | **19.51** | **20.99** | 21.93 | 24.05 |

## What this shows

- Both machine learning models cut the error of the best naive baseline by about 59% (50.2 to about 20.7 gCO2/kWh).
- SARIMAX is excellent in the first one or two hours (it continues the latest observed level) but decays quickly towards the naive baselines, because Fourier terms plus three linear weather regressors cannot capture the non-linear wind effect.
- XGBoost and the LSTM are almost tied overall. The LSTM is better up to about 12 hours ahead and XGBoost is better from about 24 hours. XGBoost is flat across horizons because one global model is shared by all horizons, which leaves it weaker than SARIMAX in the first two hours.
- These are validation scores. Hyperparameters (XGBoost) and early stopping (both XGBoost and the LSTM) used the validation year, so the scores are slightly optimistic. The untouched test year in Phase 4 gives the unbiased comparison.

## Model details

- SARIMAX: order chosen by AIC over p in 1 to 3 and q in 0 to 2 (selected (3,0,0), AIC grid in `phase3_sarimax.json`). Daily (3 harmonics) and weekly (2 harmonics) Fourier terms, wind power proxy, solar radiation, temperature and a bank holiday flag. Parameters estimated on the 8 weeks before validation, then re-filtered on the latest 8 weeks before every forecast.
- XGBoost: one direct multi-horizon model with the horizon as a feature. A random search over 12 settings with early stopping chose max_depth 6, min_child_weight 1, subsample 0.6, colsample_bytree 0.5, reg_lambda 0.1, learning rate 0.05, 526 trees (all trials in `models/xgb_trials.json`).
- LSTM: encoder of 64 units over the last 4 days (target, weather, calendar), decoder of 64 units over the 96 future steps with the forecast weather and calendar, MAE loss, Adam, early stopping (19 epochs, 3.9 minutes on CPU).
