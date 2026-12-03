import pandas as pd

from src.config import CI_API, INTERIM, RAW, START
from src.data.http import get

CACHE = RAW / "carbon_api"
OUT = INTERIM / "carbon_api.parquet"
CACHE.mkdir(parents=True, exist_ok=True)


def _chunk(start, end):
    url = f"{CI_API}/intensity/{start:%Y-%m-%dT%H:%MZ}/{end:%Y-%m-%dT%H:%MZ}"
    rows = get(url).json()["data"]
    return pd.DataFrame(
        {
            "time": pd.to_datetime([x["from"] for x in rows], utc=True),
            "neso_forecast": [x["intensity"].get("forecast") for x in rows],
            "neso_actual": [x["intensity"].get("actual") for x in rows],
        }
    )


def run(start=START, end=None):
    end = end or pd.Timestamp.now(tz="UTC").floor("D")
    parts, s = [], start
    while s < end:
        e = min(s + pd.Timedelta(days=14), end)
        f = CACHE / f"{s:%Y%m%d}_{e:%Y%m%d}.parquet"
        # completed chunks never change, so only the most recent one is re-downloaded
        if f.exists() and e < end:
            part = pd.read_parquet(f)
        else:
            part = _chunk(s, e - pd.Timedelta(minutes=30))
            part.to_parquet(f)
        parts.append(part)
        s = e
    df = pd.concat(parts).drop_duplicates("time").set_index("time").sort_index()
    df = df[(df.index >= start) & (df.index < end)]
    df.to_parquet(OUT)
    print(f"Carbon Intensity API: {len(df):,} rows, {df.index.min()} to {df.index.max()}")
    return df


if __name__ == "__main__":
    run()
