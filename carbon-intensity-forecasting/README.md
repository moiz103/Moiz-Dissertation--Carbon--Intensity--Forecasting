# Forecasting and Explaining GB Grid Carbon Intensity

MSc project (COMP11128), University of the West of Scotland, December 2026. Author: Moiz Ur Rehman. Supervisor: Christy Jackson Joshua.

I am building a pipeline that forecasts Great Britain's half-hourly grid carbon intensity up to 48 hours ahead, explains the forecasts with SHAP, and shows the greenest times to use electricity in a Streamlit dashboard.

## Status

| Phase | Content | Status |
|---|---|---|
| 1 | Data pipeline and quality checks | Done |
| 2 | Exploratory analysis and features | Done |
| 3 | Models (seasonal naive, SARIMAX, XGBoost, LSTM) | Done |
| 4 | Evaluation, NESO benchmark, load-shifting simulation, SHAP | Done |
| 5 | Dashboard and release | Done |

## Data sources

All sources are free, need no API key and contain no personal data.

| Source | Used for |
|---|---|
| [NESO Historic generation mix](https://www.neso.energy/data-portal/historic-generation-mix) | Fuel mix (EDA, gap filling, glitch checks) |
| [Carbon Intensity API](https://api.carbonintensity.org.uk) | Target (actual intensity) and NESO's published forecast |
| [Open-Meteo Historical Forecast API](https://open-meteo.com/en/docs/historical-forecast-api) | Short-range archived weather forecasts from 2022 |
| [Open-Meteo Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api) | Genuine day-ahead weather forecasts (made 1 and 2 days before), from March 2024 |

Weather is pulled for 12 sites covering the main wind zones, the southern solar belt and the large demand centres (see `src/config.py`).

## Running it

```bash
python -m venv C:\venvs\carbon      # short path: TensorFlow breaks Windows' 260 character path limit otherwise
C:\venvs\carbon\Scripts\activate
pip install -r requirements.txt
python run_phase1.py          # downloads everything and builds data/processed/dataset.parquet (about 9 min first time)
python run_phase2.py          # feature tables, EDA figures and summary
python run_phase3.py          # fits all models, scores them on the validation year (about 40 min on a laptop CPU)
python -m src.backtest        # test-year rolling-origin refits (about 25 min)
python -m src.evaluate        # scores, Diebold-Mariano tests, EV charging simulation, SHAP, figures
python -m src.final_model     # refits XGBoost on all data for the dashboard
streamlit run app/streamlit_app.py   # live dashboard at http://localhost:8501
python -m pytest tests        # unit tests (quality, leakage, split, metric, DM, windows, app render)
```

Downloads are cached in `data/raw`, so later runs only fetch the newest chunk.

The raw and processed data (about 135 MB) are not included because `run_phase1.py` downloads them again from the free sources. The trained dashboard model (`models/xgb_final.json`) and the last saved live forecast (`data/live`) are included, so the dashboard and the tests run straight after `pip install`. The validation and fold models are rebuilt by `run_phase3.py` and `python -m src.backtest`.

## What I found while building the data pipeline

1. **The NESO historic file changes behaviour in March 2026.** Its `CARBON_INTENSITY` column stops matching its own fuel mix (the mean gap to the API was 3.5 to 5.9 gCO2/kWh per year from 2022 to 2025, then 21.3 in 2026). The Carbon Intensity API actual stays consistent with the fuel mix, so I use the API actual as the target.
2. **Timestamps differ between sources.** NESO labels each half-hour by its end and the API by its start. I shift the NESO data back 30 minutes; after that, the correlation between the target and the fuel-mix reconstruction is 0.993 with no lag.
3. **The API has a few glitches**, such as runs of zeros. A value is treated as a glitch when it is non-positive or differs by more than 55 g from both the fuel-mix reconstruction and NESO's own forecast. Only 8 of 84,047 values were flagged.
4. **The archived NESO forecast is not a fixed-lead forecast.** It is revised as delivery approaches (mean absolute error about 9.8 gCO2/kWh), so I treat it as a short-range reference in the benchmark rather than a like-for-like day-ahead competitor.
5. **Gaps are rare (0.2%).** Gaps up to 3 hours are interpolated, and longer ones are filled from the fuel-mix reconstruction. Every row has a `target_source` column, and evaluation will use `api` rows only.
6. **Day-ahead weather forecasts only exist from March 2024**, so the dataset carries both the short-range weather (2022 onwards, for the long training history) and the true day-ahead weather (for realistic testing).

Full numbers are in `reports/phase1_data_quality.md`, and every column is described in `reports/data_dictionary.md`.

## Exploratory analysis and features

The EDA figures are in `reports/figures/` and my notes on them are in `reports/phase2_findings.md`. The forecasting problem is set up as a direct multi-horizon table: one forecast issued every day at 12:00 UTC for the next 96 half-hours, with every feature restricted to what was known at issue time. I build it twice, once with short-range weather (2022 onwards) and once with genuine day-ahead weather (March 2024 onwards).

## Models

Validation results and my notes are in `reports/phase3_findings.md`. In short, XGBoost (MAE 20.70) and the LSTM (20.84) both cut the error of the best naive baseline by about 59%; the LSTM is stronger up to 12 hours ahead and XGBoost beyond 24 hours.

## Test-year results

On the untouched test year (Oct 2025 to Oct 2026) with genuine day-ahead weather, XGBoost has the lowest error (MAE 20.88 gCO2/kWh), ahead of the LSTM (22.37, Diebold-Mariano p = 0.017), SARIMAX (38.53) and the best naive baseline (48.25). Scheduling a 3 hour overnight EV charge with the XGBoost or LSTM forecast cuts its carbon by 26% compared with charging at plug-in, 88% of what perfect foresight achieves. Full results and my notes are in `reports/phase4_findings.md`.

## Dashboard

`streamlit run app/streamlit_app.py` opens a live dashboard. Every 30 minutes it pulls the latest carbon intensity and NESO forecast from the Carbon Intensity API, the latest fuel mix from the NESO data portal and fresh weather forecasts from Open-Meteo, then:

- forecasts the next 48 hours with the final XGBoost model and plots it against NESO's official forecast;
- finds the cleanest window for a job of any length (1 to 6 hours), for the next 48 hours, tonight, tomorrow daytime or a custom range;
- explains any half-hour with SHAP, grouped into readable drivers such as forecast wind power or time of day;
- shows the test-year accuracy and the EV charging results.

If a live source is down, it shows the last saved forecast with a warning.

## Project layout

```
run_phase1.py
src/config.py                     paths, dates, weather sites
src/data/http.py                  requests with retry and backoff
src/data/fetch_neso.py            NESO generation mix
src/data/fetch_carbon_api.py      Carbon Intensity API history (cached 14 day chunks)
src/data/fetch_weather.py         Open-Meteo short-range and day-ahead weather
src/data/quality.py               quality checks, gap filling, glitch detection
src/data/build_dataset.py         merge, align, clean, report
src/features.py                   multi-horizon feature tables
src/eda.py                        figures and summary statistics
src/plot_style.py                 shared chart style
src/split.py                      train / validation / test split with purging
src/metrics.py                    MAE, RMSE, MAPE overall and by horizon
src/models/                       naive, sarimax, xgb, lstm
src/train.py                      Phase 3 training and validation
src/backtest.py                   Phase 4 rolling-origin refits on the test year
src/evaluate.py                   scores, DM tests, load shifting, SHAP, figures
src/final_model.py                XGBoost refit on all data for the dashboard
src/live.py                       live data fetch, features, forecast, SHAP, best windows
app/streamlit_app.py              Streamlit dashboard
tests/test_quality.py
tests/test_features.py            leakage and horizon checks
tests/test_models.py              split purging, metrics, Fourier terms, DM test
tests/test_live.py                best-window finder and dashboard render test
```

## Attribution

Carbon intensity data: National Energy System Operator (NESO), Carbon Intensity API. Generation mix: NESO Data Portal. Weather data: Open-Meteo.com (CC BY 4.0).
