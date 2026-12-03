"""Turns the half-hourly dataset into a direct multi-horizon table.

One row = one forecast issued at `issue_time` for the half-hour starting at `target_time`.
Every feature uses only information available at `issue_time`.
"""
import holidays
import numpy as np
import pandas as pd

from src.config import PROCESSED, PREVIOUS_RUNS_START

ISSUE_HOUR = 12
STEPS = 96  # 48 hours of half-hours
HALF_HOUR = pd.Timedelta(minutes=30)

WIND_OFFSHORE = ["dogger_bank", "hornsea", "east_anglia_offshore", "irish_sea"]
WIND_ONSHORE = ["inverness", "edinburgh"]
SOLAR = ["hampshire", "cornwall", "cambridgeshire", "london", "birmingham"]
DEMAND = ["london", "birmingham", "manchester"]
GEN_SHARES = ["wind_perc", "wind_emb_perc", "solar_perc", "gas_perc", "nuclear_perc", "imports_perc"]


def wind_power_proxy(speed, cut_in=3.0, rated=12.0, cut_out=25.0):
    p = ((speed - cut_in) / (rated - cut_in)).clip(0, 1) ** 3
    return p.where(speed < cut_out, 0.0)


def weather_block(df, prefix, suffix=""):
    """Aggregated weather drivers from the per-site columns of one weather source."""
    col = lambda site, var: f"{prefix}{site}__{var}{suffix}"
    wind_sites = WIND_OFFSHORE + WIND_ONSHORE
    out = pd.DataFrame(index=df.index)
    out["wind_offshore"] = df[[col(s, "wind_speed_100m") for s in WIND_OFFSHORE]].mean(axis=1)
    out["wind_onshore"] = df[[col(s, "wind_speed_100m") for s in WIND_ONSHORE]].mean(axis=1)
    out["wind_power_proxy"] = sum(wind_power_proxy(df[col(s, "wind_speed_100m")]) for s in wind_sites) / len(wind_sites)
    out["solar_radiation"] = df[[col(s, "shortwave_radiation") for s in SOLAR]].mean(axis=1)
    out["cloud_cover"] = df[[col(s, "cloud_cover") for s in SOLAR]].mean(axis=1)
    out["temperature_demand"] = df[[col(s, "temperature_2m") for s in DEMAND]].mean(axis=1)
    for s in wind_sites:
        out[f"wind_{s}"] = df[col(s, "wind_speed_100m")]
    for s in SOLAR:
        out[f"radiation_{s}"] = df[col(s, "shortwave_radiation")]
    return out


def calendar(times):
    local = times.tz_convert("Europe/London")
    hod = local.hour + local.minute / 60
    doy = local.dayofyear
    gb = holidays.country_holidays("GB", subdiv="ENG", years=range(local.year.min(), local.year.max() + 1))
    return pd.DataFrame({
        "hour_local": hod,
        "hour_sin": np.sin(2 * np.pi * hod / 24),
        "hour_cos": np.cos(2 * np.pi * hod / 24),
        "dow": local.dayofweek,
        "is_weekend": (local.dayofweek >= 5).astype(int),
        "is_holiday": pd.Index(local.date).isin(list(gb.keys())).astype(int),
        "month": local.month,
        "doy_sin": np.sin(2 * np.pi * doy / 365.25),
        "doy_cos": np.cos(2 * np.pi * doy / 365.25),
    }, index=times)


def build_table(df, weather_mode="short_range", issue_hour=ISSUE_HOUR, steps=STEPS, issues=None):
    y = df["target"]
    if issues is None:
        first_issue = (df.index.min() + pd.Timedelta(days=8)).normalize() + pd.Timedelta(hours=issue_hour)
        last_issue = df.index.max() - steps * HALF_HOUR
        if weather_mode == "day_ahead":
            first_issue = max(first_issue, PREVIOUS_RUNS_START + pd.Timedelta(days=3, hours=issue_hour))
        issues = pd.date_range(first_issue, last_issue, freq="D")
    issues = pd.DatetimeIndex(issues)

    k = np.arange(steps)
    issue = np.repeat(issues.values, steps)
    target = issue + np.tile(k, len(issues)) * HALF_HOUR.to_timedelta64()
    t = pd.DatetimeIndex(target, tz="UTC")
    i = pd.DatetimeIndex(issue, tz="UTC")

    tab = pd.DataFrame({"issue_time": i, "target_time": t, "step": np.tile(k, len(issues))})
    tab["horizon_h"] = (tab["step"] + 1) / 2
    tab["y"] = y.reindex(t).to_numpy()
    tab["target_source"] = df["target_source"].reindex(t).to_numpy()
    tab["neso_forecast"] = df["neso_forecast"].reindex(t).to_numpy()

    # the latest completed half-hour at issue time starts 30 minutes before it
    last = i - HALF_HOUR
    roll3 = y.rolling(6).mean()
    roll24 = y.rolling(48).mean()
    tab["y_last"] = y.reindex(last).to_numpy()
    tab["y_mean_3h"] = roll3.reindex(last).to_numpy()
    tab["y_mean_24h"] = roll24.reindex(last).to_numpy()
    tab["y_lag_48h"] = y.reindex(t - pd.Timedelta(hours=48)).to_numpy()
    tab["y_lag_7d"] = y.reindex(t - pd.Timedelta(days=7)).to_numpy()
    tab["y_same_time_mean_2to7d"] = np.mean(
        [y.reindex(t - pd.Timedelta(days=d)).to_numpy() for d in range(2, 8)], axis=0)
    for g in GEN_SHARES:
        tab[f"share_{g.replace('_perc', '')}_last"] = df[f"gen_{g}"].reindex(last).to_numpy()

    tab = tab.join(calendar(t).reset_index(drop=True))

    if weather_mode == "short_range":
        wx = weather_block(df, "wx_").reindex(t)
    elif weather_mode == "day_ahead":
        # a run from one day before the target is already out at issue time when the
        # horizon is up to 24 h; beyond that only the run from two days before is
        d1 = weather_block(df, "wxda_", "_previous_day1").reindex(t)
        d2 = weather_block(df, "wxda_", "_previous_day2").reindex(t)
        near = (tab["horizon_h"] <= 24).to_numpy()[:, None]
        wx = pd.DataFrame(np.where(near, d1.to_numpy(), d2.to_numpy()), index=d1.index, columns=d1.columns)
    else:
        raise ValueError(weather_mode)
    tab = tab.join(wx.reset_index(drop=True))
    return tab


def run():
    df = pd.read_parquet(PROCESSED / "dataset.parquet")
    for mode in ("short_range", "day_ahead"):
        tab = build_table(df, mode)
        tab.to_parquet(PROCESSED / f"features_{mode}.parquet")
        print(f"{mode}: {len(tab):,} rows x {tab.shape[1]} cols, issues {tab.issue_time.nunique():,}, "
              f"{tab.issue_time.min():%Y-%m-%d} to {tab.issue_time.max():%Y-%m-%d}, "
              f"rows with any missing feature {tab.drop(columns=['neso_forecast']).isna().any(axis=1).sum():,}")


if __name__ == "__main__":
    run()
