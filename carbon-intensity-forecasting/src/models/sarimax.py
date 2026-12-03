"""Dynamic harmonic regression: ARMA errors, Fourier terms for daily and weekly cycles, and weather.

A seasonal ARIMA with a period of 48 half-hours (or 336 for the week) is too slow to estimate,
so the seasonality is carried by Fourier regressors and the ARMA part handles the short-run
dynamics. This is the standard approach for high-frequency series (Hyndman and Athanasopoulos, 2021).
"""
import itertools
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from src.features import calendar, weather_block

WEATHER = ["wind_power_proxy", "solar_radiation", "temperature_demand"]
WINDOW = 8 * 7 * 48  # eight weeks of half-hours


def fourier(times, k_day=3, k_week=2):
    t = (times - pd.Timestamp("2022-01-01", tz="UTC")).total_seconds().to_numpy() / 1800
    cols = {}
    for k in range(1, k_day + 1):
        cols[f"d_sin{k}"] = np.sin(2 * np.pi * k * t / 48)
        cols[f"d_cos{k}"] = np.cos(2 * np.pi * k * t / 48)
    for k in range(1, k_week + 1):
        cols[f"w_sin{k}"] = np.sin(2 * np.pi * k * t / 336)
        cols[f"w_cos{k}"] = np.cos(2 * np.pi * k * t / 336)
    return pd.DataFrame(cols, index=times)


def exog_history(df):
    wx = weather_block(df, "wx_")[WEATHER]
    return pd.concat([fourier(df.index), wx, calendar(df.index)[["is_holiday"]]], axis=1)


def exog_future(rows):
    """Future regressors for one issue, taken from its feature-table rows (so weather mode is respected)."""
    t = pd.DatetimeIndex(rows["target_time"])
    wx = rows[WEATHER].set_axis(t)
    return pd.concat([fourier(t), wx, rows[["is_holiday"]].set_axis(t)], axis=1)


class HarmonicArima:
    def __init__(self, order=(2, 0, 1)):
        self.order = order

    def fit(self, y, X):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.res = SARIMAX(y, exog=X, order=self.order, trend="c").fit(disp=False, maxiter=200)
        return self

    def forecast(self, y_hist, X_hist, X_future):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = self.res.apply(y_hist, exog=X_hist)
            return np.asarray(r.forecast(len(X_future), exog=X_future))


def select_order(y, X, ps=(1, 2, 3), qs=(0, 1, 2)):
    best, table = None, []
    for p, q in itertools.product(ps, qs):
        try:
            m = HarmonicArima((p, 0, q)).fit(y, X)
            table.append({"order": f"({p},0,{q})", "aic": round(float(m.res.aic), 1)})
            if best is None or m.res.aic < best.res.aic:
                best = m
        except Exception as e:
            table.append({"order": f"({p},0,{q})", "aic": None, "error": str(e)[:80]})
    return best, table


def predict_table(model, df, tab, X_hist_all):
    y = df["target"]
    preds = np.full(len(tab), np.nan)
    pos = {iss: np.where(tab["issue_time"].to_numpy() == iss)[0] for iss in tab["issue_time"].unique()}
    for iss, idx in pos.items():
        t0 = pd.Timestamp(iss)
        hist = y[(y.index < t0) & (y.index >= t0 - pd.Timedelta(minutes=30) * WINDOW)]
        rows = tab.iloc[idx].sort_values("step")
        f = model.forecast(hist.to_numpy(), X_hist_all.loc[hist.index].to_numpy(), exog_future(rows).to_numpy())
        preds[idx[np.argsort(tab.iloc[idx]["step"].to_numpy())]] = f
    return preds
