import pandas as pd

from src.config import INTERIM, NESO_GENMIX_URL, RAW
from src.data.http import get

RAW_FILE = RAW / "neso_generation_mix.csv"
OUT = INTERIM / "neso_generation_mix.parquet"


def download():
    print("NESO generation mix: downloading")
    r = get(NESO_GENMIX_URL, stream=True, timeout=300)
    with open(RAW_FILE, "wb") as f:
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)


def load():
    df = pd.read_csv(RAW_FILE)
    df["DATETIME"] = pd.to_datetime(df["DATETIME"], utc=True)
    df = df.rename(columns=str.lower).rename(columns={"datetime": "time"})
    df = df.sort_values("time").drop_duplicates("time").set_index("time")
    return df


def run(refresh=True):
    if refresh or not RAW_FILE.exists():
        download()
    df = load()
    df.to_parquet(OUT)
    print(f"NESO generation mix: {len(df):,} rows, {df.index.min()} to {df.index.max()}")
    return df


if __name__ == "__main__":
    run()
