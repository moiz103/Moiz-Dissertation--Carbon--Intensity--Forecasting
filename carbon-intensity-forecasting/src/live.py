"""Live 48 hour forecast for the dashboard: fetch the latest data, build features, predict, explain."""
import json

import numpy as np
import pandas as pd
import xgboost

from src.config import CI_API, DATA, ROOT, SITES, WEATHER_VARS
from src.data import quality as q
from src.data.http import get
from src.features import GEN_SHARES, STEPS, build_table

NESO_DATASTORE = "https://api.neso.energy/api/3/action/datastore_search"
NESO_GENMIX_RESOURCE = "f93d1835-75bc-43e5-84ad-12472b180a98"
OM_FORECAST = "https://api.open-meteo.com/v1/forecast"
CACHE = DATA / "live"
CACHE.mkdir(parents=True, exist_ok=True)
HALF_HOUR = pd.Timedelta(minutes=30)


def fetch_history(now, days=8):
    start = now - pd.Timedelta(days=days)
    rows = get(f"{CI_API}/intensity/{start:%Y-%m-%dT%H:%MZ}/{now:%Y-%m-%dT%H:%MZ}").json()["data"]
    s = pd.Series([x["intensity"].get("actual") for x in rows],
                  index=pd.to_datetime([x["from"] for x in rows], utc=True), dtype=float)
    s = s[~s.index.duplicated()].sort_index()
    s = s.mask(s <= 0)
    return s.interpolate(method="time", limit=6, limit_area="inside")


def fetch_genmix(rows=400):
    res = get(NESO_DATASTORE, params={"resource_id": NESO_GENMIX_RESOURCE, "sort": "DATETIME desc",
                                      "limit": rows}).json()["result"]["records"]
    g = pd.DataFrame(res)
    # NESO labels each half-hour by its end; the rest of the pipeline uses the start
    g.index = pd.to_datetime(g["DATETIME"], utc=True) - HALF_HOUR
    out = pd.DataFrame({f"gen_{c}": pd.to_numeric(g[c.replace("_perc", "").upper() + "_perc"], errors="coerce") for c in GEN_SHARES}, index=g.index)
    return out.sort_index()


def fetch_weather(past_days=8, forecast_days=3):
    params = {"latitude": ",".join(str(v[0]) for v in SITES.values()),
              "longitude": ",".join(str(v[1]) for v in SITES.values()),
              "hourly": ",".join(WEATHER_VARS), "past_days": past_days, "forecast_days": forecast_days,
              "timezone": "UTC", "wind_speed_unit": "ms"}
    body = get(OM_FORECAST, params=params).json()
    frames = []
    for site, loc in zip(SITES, body if isinstance(body, list) else [body]):
        h = pd.DataFrame(loc["hourly"])
        h.index = pd.to_datetime(h.pop("time"), utc=True)
        frames.append(h.add_prefix(f"wx_{site}__"))
    return q.hourly_to_half_hourly(pd.concat(frames, axis=1))


def fetch_neso_forecast(t0):
    rows = get(f"{CI_API}/intensity/{t0:%Y-%m-%dT%H:%MZ}/fw48h").json()["data"]
    return pd.Series([x["intensity"].get("forecast") for x in rows],
                     index=pd.to_datetime([x["from"] for x in rows], utc=True), dtype=float)


def build_frame(now=None):
    now = (now or pd.Timestamp.now(tz="UTC")).floor("30min")
    y = fetch_history(now)
    t0 = y.last_valid_index() + HALF_HOUR
    idx = pd.date_range(y.index.min(), t0 + STEPS * HALF_HOUR, freq="30min")
    gen = fetch_genmix().reindex(idx).ffill(limit=8)
    wx = fetch_weather().reindex(idx)
    neso = fetch_neso_forecast(t0).reindex(idx)
    df = pd.concat([y.reindex(idx).rename("target"), neso.rename("neso_forecast"), gen, wx], axis=1)
    df["target_source"] = "api"
    return df, t0


def load_model():
    meta = json.loads((ROOT / "models" / "xgb_final_meta.json").read_text())
    model = xgboost.XGBRegressor()
    model.load_model(ROOT / "models" / "xgb_final.json")
    return model, meta["features"]


def forecast(now=None):
    df, t0 = build_frame(now)
    tab = build_table(df, "short_range", issues=[t0])
    model, cols = load_model()
    tab["xgb"] = model.predict(tab[cols])
    history = df["target"].loc[:t0 - HALF_HOUR].iloc[-96:]
    return tab, history, t0


_EXPLAINER = {}


def explain(tab, row):
    import shap
    if "e" not in _EXPLAINER:
        model, cols = load_model()
        _EXPLAINER["e"], _EXPLAINER["cols"] = shap.TreeExplainer(model), cols
    explainer, cols = _EXPLAINER["e"], _EXPLAINER["cols"]
    sv = explainer.shap_values(tab.loc[[row], cols])[0]
    return pd.Series(sv, index=cols), float(np.atleast_1d(explainer.expected_value)[0])


def best_windows(times, values, hours=3, start=None, end=None, top=3):
    """Cleanest non-overlapping windows of `hours` inside [start, end), ranked by mean forecast."""
    s = pd.Series(np.asarray(values, float), index=pd.DatetimeIndex(times))
    if start is not None:
        s = s[s.index >= start]
    if end is not None:
        s = s[s.index < end]
    n = int(hours * 2)
    if len(s) < n:
        return []
    mean = s.rolling(n).mean().shift(-(n - 1)).dropna()
    picks, taken = [], np.zeros(len(s), bool)
    pos = {t: i for i, t in enumerate(s.index)}
    for t, v in mean.sort_values().items():
        i = pos[t]
        if taken[i:i + n].any():
            continue
        taken[i:i + n] = True
        picks.append({"start": t, "end": t + n * HALF_HOUR, "mean": round(float(v), 1)})
        if len(picks) == top:
            break
    return picks


def forecast_with_fallback(now=None):
    """Live forecast, or the last good one if a data source is down."""
    path = CACHE / "last_forecast.parquet"
    try:
        tab, history, t0 = forecast(now)
        tab.to_parquet(path)
        history.to_frame("y").to_parquet(CACHE / "last_history.parquet")
        return tab, history, t0, None
    except Exception as e:
        if path.exists():
            tab = pd.read_parquet(path)
            history = pd.read_parquet(CACHE / "last_history.parquet")["y"]
            return tab, history, tab["issue_time"].iloc[0], f"Live data unavailable ({e}); showing the last saved forecast."
        raise
