import pandas as pd

from src.config import (INTERIM, OM_HIST_FORECAST, OM_PREVIOUS_RUNS, PREVIOUS_RUNS_START, RAW, SITES,
                        START, WEATHER_VARS)
from src.data.http import get

CACHE = RAW / "weather"
CACHE.mkdir(parents=True, exist_ok=True)


def _fetch(url, variables, start, end):
    params = {
        "latitude": ",".join(str(v[0]) for v in SITES.values()),
        "longitude": ",".join(str(v[1]) for v in SITES.values()),
        "start_date": f"{start:%Y-%m-%d}",
        "end_date": f"{end:%Y-%m-%d}",
        "hourly": ",".join(variables),
        "timezone": "UTC",
        "wind_speed_unit": "ms",
    }
    body = get(url, params=params, timeout=300).json()
    body = body if isinstance(body, list) else [body]
    frames = []
    for site, loc in zip(SITES, body):
        h = pd.DataFrame(loc["hourly"])
        h["time"] = pd.to_datetime(h["time"], utc=True)
        frames.append(h.set_index("time").add_prefix(f"{site}__"))
    return pd.concat(frames, axis=1)


def _yearly(url, variables, start, end, tag):
    parts = []
    for year in range(start.year, end.year + 1):
        s = max(start, pd.Timestamp(f"{year}-01-01", tz="UTC"))
        e = min(end, pd.Timestamp(f"{year}-12-31", tz="UTC"))
        f = CACHE / f"{tag}_{year}.parquet"
        if f.exists() and year < end.year:
            parts.append(pd.read_parquet(f))
            continue
        print(f"  {tag}: fetching {s:%Y-%m-%d} to {e:%Y-%m-%d}")
        part = _fetch(url, variables, s, e)
        part.to_parquet(f)
        parts.append(part)
    df = pd.concat(parts).sort_index()
    return df[~df.index.duplicated()]


def run(end=None):
    end = end or pd.Timestamp.now(tz="UTC").floor("D") - pd.Timedelta(days=1)

    # short-range archived forecasts (first hours of each model run, stitched together)
    hist = _yearly(OM_HIST_FORECAST, WEATHER_VARS, START, end, "historical_forecast")
    hist.to_parquet(INTERIM / "weather_short_range.parquet")
    print(f"Weather short-range: {hist.shape[0]:,} hours x {hist.shape[1]} columns")

    # true day-ahead forecasts: what the models said 1 and 2 days before each hour
    lead_vars = [f"{v}_previous_day{d}" for v in WEATHER_VARS for d in (1, 2)]
    prev = _yearly(OM_PREVIOUS_RUNS, lead_vars, PREVIOUS_RUNS_START, end, "previous_runs")
    prev.to_parquet(INTERIM / "weather_day_ahead.parquet")
    print(f"Weather day-ahead: {prev.shape[0]:,} hours x {prev.shape[1]} columns")
    return hist, prev


if __name__ == "__main__":
    run()
