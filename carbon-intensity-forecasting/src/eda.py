import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import acf, adfuller, kpss

from src import plot_style as ps
from src.config import INTERIM, PROCESSED, REPORTS
from src.features import weather_block

FIG = REPORTS / "figures"
FIG.mkdir(parents=True, exist_ok=True)
UNIT = "gCO₂/kWh"
SEASON = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring",
          6: "Summer", 7: "Summer", 8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn"}


def fig_fuel_mix(genmix):
    groups = {"Gas": ["gas"], "Coal": ["coal"], "Nuclear": ["nuclear"], "Wind": ["wind", "wind_emb"],
              "Solar": ["solar"], "Imports": ["imports"], "Biomass": ["biomass"],
              "Other": ["hydro", "storage", "other"]}
    yearly = genmix[sum(groups.values(), [])].resample("YS").sum()
    shares = pd.DataFrame({k: yearly[v].sum(axis=1) for k, v in groups.items()})
    shares = shares.div(shares.sum(axis=1), axis=0) * 100
    shares = shares[(shares.index.year >= 2009) & (shares.index.year < pd.Timestamp.now().year)]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.stackplot(shares.index.year, shares.T.values, labels=shares.columns, colors=ps.SERIES,
                 edgecolor=ps.SURFACE, linewidth=1)
    ax.set(title="GB generation mix by year", ylabel="Share of generation (%)", xlim=(shares.index.year.min(), shares.index.year.max()), ylim=(0, 100))
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1))
    ps.save(fig, FIG / "01_fuel_mix_by_year.png")
    return shares.round(1)


def fig_long_term(genmix, df):
    file_ci = genmix["carbon_intensity"].resample("MS").mean()
    file_ci = file_ci[file_ci.index < "2026-03-01"]
    api = df["target"].resample("MS").mean()
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(file_ci.index, file_ci, label="NESO historic file (to Feb 2026)", color=ps.SERIES[0])
    ax.plot(api.index, api, label="Carbon Intensity API actual (study target)", color=ps.SERIES[1])
    ax.set(title="Monthly mean carbon intensity, 2009 to 2026", ylabel=UNIT, ylim=(0, None))
    ax.legend(loc="upper right")
    ps.save(fig, FIG / "02_long_term_intensity.png")
    yearly = genmix["carbon_intensity"].resample("YS").mean()
    yearly = yearly[yearly.index.year >= 2009]
    return {str(k.year): round(v, 1) for k, v in yearly.items() if k.year in (2009, 2015, 2020, 2025)}


def fig_study_period(df):
    daily = df["target"].resample("D").mean()
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(daily.index, daily, lw=0.8, color=ps.SEQUENTIAL[2], label="Daily mean")
    ax.plot(daily.index, daily.rolling(30, center=True).mean(), color=ps.SERIES[0], label="30 day rolling mean")
    ax.set(title="Carbon intensity over the study period", ylabel=UNIT, ylim=(0, None))
    ax.legend(loc="upper right")
    ps.save(fig, FIG / "03_study_period.png")


def _local(df):
    loc = df.index.tz_convert("Europe/London")
    return df.assign(hour=loc.hour + loc.minute / 60, month=loc.month, dow=loc.dayofweek,
                     season=pd.Series(loc.month, index=df.index).map(SEASON))


def fig_daily_profiles(d):
    prof = d.groupby(["season", "hour"])["target"].mean().unstack(0)[["Winter", "Spring", "Summer", "Autumn"]]
    fig, ax = plt.subplots(figsize=(8, 4))
    for i, s in enumerate(prof.columns):
        ax.plot(prof.index, prof[s], label=s, color=ps.SERIES[i])
    ax.set(title="Average daily profile by season (UK local time)", xlabel="Hour of day", ylabel=UNIT, xticks=range(0, 25, 3))
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.15))
    ps.save(fig, FIG / "04_daily_profile_by_season.png")

    wk = d.assign(day=np.where(d.dow >= 5, "Weekend", "Weekday")).groupby(["day", "hour"])["target"].mean().unstack(0)
    fig, ax = plt.subplots(figsize=(8, 4))
    for i, s in enumerate(["Weekday", "Weekend"]):
        ax.plot(wk.index, wk[s], label=s, color=ps.SERIES[i])
    ax.set(title="Weekday versus weekend profile", xlabel="Hour of day", ylabel=UNIT, xticks=range(0, 25, 3))
    ax.legend(loc="upper left")
    ps.save(fig, FIG / "05_weekday_weekend.png")

    heat = d.groupby(["month", "hour"])["target"].mean().unstack(1)
    fig, ax = plt.subplots(figsize=(9, 4))
    im = ax.imshow(heat.values, aspect="auto", cmap=ps.seq_cmap(), origin="upper",
                   extent=[0, 24, 12.5, 0.5])
    ax.set(title="Mean carbon intensity by month and hour", xlabel="Hour of day (UK local time)", ylabel="Month",
           yticks=range(1, 13), xticks=range(0, 25, 3))
    ax.set_yticklabels(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.grid(False)
    fig.colorbar(im, ax=ax, label=UNIT)
    ps.save(fig, FIG / "06_month_hour_heatmap.png")
    return prof.round(1), wk.round(1)


def fig_weather(df):
    wx = weather_block(df, "wx_")
    y = df["target"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    pairs = [("wind_offshore", "Offshore wind speed at 100 m (m/s)", None),
             ("solar_radiation", "Solar radiation (W/m²), daytime", wx["solar_radiation"] > 20),
             ("temperature_demand", "Temperature at demand centres (°C)", None)]
    corr = {}
    for ax, (c, label, mask) in zip(axes, pairs):
        x = wx[c] if mask is None else wx[c][mask]
        yy = y.reindex(x.index)
        ax.hexbin(x, yy, gridsize=45, cmap=ps.seq_cmap(), mincnt=1, bins="log")
        ax.set(xlabel=label)
        ax.grid(False)
        corr[c] = round(float(np.corrcoef(x, yy)[0, 1]), 3)
        ax.text(0.97, 0.95, f"r = {corr[c]:.2f}", transform=ax.transAxes, ha="right", va="top", color=ps.INK_2)
    axes[0].set_ylabel(UNIT)
    fig.suptitle("Weather drivers of carbon intensity (short-range forecasts, 2022 to 2026)",
                 x=0.06, y=1.0, ha="left", fontweight="bold", fontsize=12, color=ps.INK)
    fig.tight_layout()
    ps.save(fig, FIG / "07_weather_drivers.png")
    corr["wind_power_proxy"] = round(float(wx["wind_power_proxy"].corr(y)), 3)
    return corr


def fig_acf(df):
    lags = 7 * 48
    a = acf(df["target"], nlags=lags, fft=True)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.vlines(np.arange(lags + 1) / 48, 0, a, color=ps.SERIES[0], lw=0.8)
    ax.axhline(0, color=ps.AXIS, lw=0.8)
    ax.set(title="Autocorrelation of carbon intensity up to 7 days", xlabel="Lag (days)", ylabel="ACF", xticks=range(0, 8))
    ps.save(fig, FIG / "08_acf.png")
    return {f"{h}h": round(float(a[h * 2]), 3) for h in (1, 6, 24, 48)} | {"7d": round(float(a[lags]), 3)}


def weather_forecast_skill(df):
    """How far the genuine day-ahead weather drifts from the short-range forecast."""
    out = {}
    da_period = df.index >= pd.Timestamp("2024-03-01", tz="UTC")
    ref = weather_block(df[da_period], "wx_")
    for d in (1, 2):
        da = weather_block(df[da_period], "wxda_", f"_previous_day{d}")
        out[f"day{d}"] = {c: round(float((da[c] - ref[c]).abs().mean()), 2)
                          for c in ["wind_offshore", "wind_onshore", "solar_radiation", "temperature_demand"]}
    return out


def stationarity(df):
    daily = df["target"].resample("D").mean().dropna()
    adf = adfuller(df["target"], maxlag=48, autolag=None)
    kp = kpss(daily, regression="c", nlags="auto")
    return {"adf_stat_half_hourly": round(adf[0], 2), "adf_p": round(adf[1], 4),
            "kpss_stat_daily": round(kp[0], 3), "kpss_p": round(kp[1], 3)}


def feature_correlations():
    tab = pd.read_parquet(PROCESSED / "features_short_range.parquet")
    tab = tab[tab.target_source == "api"]
    num = tab.drop(columns=["issue_time", "target_time", "target_source", "y", "neso_forecast"])
    c = num.corrwith(tab["y"]).sort_values(key=abs, ascending=False)
    by_h = {}
    for h in (1, 12, 24, 48):
        sub = tab[tab.horizon_h == h]
        by_h[f"{h}h"] = {k: round(float(sub[k].corr(sub["y"])), 3) for k in ["y_last", "y_lag_48h", "wind_power_proxy"]}
    return c.round(3), by_h


def run():
    ps.apply()
    df = pd.read_parquet(PROCESSED / "dataset.parquet")
    genmix = pd.read_parquet(INTERIM / "neso_generation_mix.parquet")
    genmix.index = genmix.index - pd.Timedelta(minutes=30)
    d = _local(df)

    res = {}
    shares = fig_fuel_mix(genmix)
    res["fuel_share_pct"] = {str(y.year): r for y, r in shares.loc[shares.index.year.isin([2009, 2015, 2020, 2025])].to_dict("index").items()}
    res["neso_file_yearly_mean_intensity"] = fig_long_term(genmix, df)
    fig_study_period(df)
    prof, wk = fig_daily_profiles(d)
    res["season_mean"] = d.groupby("season")["target"].mean().round(1).to_dict()
    res["season_profile_min_max_hour"] = {s: [float(prof[s].idxmin()), float(prof[s].idxmax())] for s in prof}
    res["year_mean"] = {str(k): round(v, 1) for k, v in d.groupby(d.index.year)["target"].mean().items()}
    res["weekday_minus_weekend_mean"] = round(float(wk["Weekday"].mean() - wk["Weekend"].mean()), 1)
    res["weather_correlation_with_target"] = fig_weather(df)
    res["acf"] = fig_acf(df)
    res["stationarity"] = stationarity(df)
    res["day_ahead_weather_mae_vs_short_range"] = weather_forecast_skill(df)
    corr, by_h = feature_correlations()
    res["top_feature_correlations"] = corr.head(15).to_dict()
    res["correlation_by_horizon"] = by_h

    (REPORTS / "eda_summary.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    run()
