import numpy as np
import pandas as pd


def missing_timestamps(index, freq="30min"):
    full = pd.date_range(index.min(), index.max(), freq=freq)
    return full.difference(index)


def duplicate_count(index):
    return int(index.duplicated().sum())


def out_of_range(series, low=0, high=800):
    return series[(series < low) | (series > high)]


def sudden_jumps(series, threshold=100):
    return series[series.diff().abs() > threshold]


def best_alignment_lag(a, b, max_lag=4):
    """Lag (in steps) of b that best matches a. Non-zero means a timezone or labelling offset."""
    scores = {lag: a.corr(b.shift(lag)) for lag in range(-max_lag, max_lag + 1)}
    return max(scores, key=scores.get), scores


def hourly_to_half_hourly(df, limit_hours=3):
    target = pd.date_range(df.index.min(), df.index.max() + pd.Timedelta(minutes=30), freq="30min")
    out = df.reindex(target).interpolate(method="time", limit=limit_hours * 2, limit_area="inside")
    return out.ffill(limit=1)


def missing_report(df):
    return pd.DataFrame({"missing": df.isna().sum(), "missing_pct": (df.isna().mean() * 100).round(3)})


def summary(series):
    s = series.dropna()
    return {"count": int(s.size), "mean": round(float(s.mean()), 1), "std": round(float(s.std()), 1),
            "min": float(s.min()), "max": float(s.max()), "median": float(np.median(s))}


def fuel_mix_intensity(shares, reference):
    """Least-squares emission factor per fuel, fitted where both inputs exist, applied everywhere."""
    ok = shares.notna().all(axis=1) & reference.notna()
    factors, *_ = np.linalg.lstsq(shares[ok].to_numpy(), reference[ok].to_numpy(), rcond=None)
    return pd.Series(shares.to_numpy() @ factors, index=shares.index)


def fill_target(series, fallback, interp_limit=6):
    filled = series.interpolate(method="time", limit=interp_limit, limit_area="inside")
    # interpolate fills the first steps of a long gap too, so undo it for gaps over the limit
    gap_id = series.notna().cumsum()
    gap_len = series.isna().groupby(gap_id).transform("sum")
    filled[series.isna() & (gap_len > interp_limit)] = np.nan
    source = pd.Series("api", index=series.index)
    source[series.isna() & filled.notna()] = "interpolated"
    rest = filled.isna()
    filled[rest] = fallback[rest].round()
    source[rest] = "fuel_mix"
    return filled, source


def glitches(series, ref_a, ref_b, threshold=55):
    """Values that are non-positive or disagree with two independent references at once."""
    return (series <= 0) | (((series - ref_a).abs() > threshold) & ((series - ref_b).abs() > threshold))
