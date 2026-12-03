import json

import pandas as pd

from src.config import INTERIM, PROCESSED, REPORTS, SITES, START, WEATHER_VARS
from src.data import quality as q

OUT = PROCESSED / "dataset.parquet"


def _weather(path, prefix):
    hourly = pd.read_parquet(path)
    return q.hourly_to_half_hourly(hourly).add_prefix(prefix)


FUELS = ["gas", "coal", "nuclear", "wind", "wind_emb", "hydro", "imports", "biomass", "other", "solar", "storage"]


def build():
    genmix = pd.read_parquet(INTERIM / "neso_generation_mix.parquet")
    api = pd.read_parquet(INTERIM / "carbon_api.parquet")
    wx = _weather(INTERIM / "weather_short_range.parquet", "wx_")
    wxda = _weather(INTERIM / "weather_day_ahead.parquet", "wxda_")

    # NESO stamps each half-hour at its end, the API at its start; align everything to start
    genmix.index = genmix.index - pd.Timedelta(minutes=30)

    end = min(genmix.index.max(), wx.index.max(), api["neso_actual"].last_valid_index())
    genmix = genmix[(genmix.index >= START) & (genmix.index <= end)]

    # From March 2026 the carbon_intensity column in the NESO file stops matching its own
    # fuel mix, while the API actual stays consistent, so the API actual is the target.
    df = genmix.rename(columns={"carbon_intensity": "neso_file_intensity"})
    df = df.rename(columns={c: f"gen_{c}" for c in df.columns if c != "neso_file_intensity"})
    df = df.join(api)

    shares = df[[f"gen_{f}" for f in FUELS]].div(df["gen_generation"], axis=0)
    df["fuel_mix_intensity"] = q.fuel_mix_intensity(shares, df["neso_actual"])
    bad = q.glitches(df["neso_actual"], df["fuel_mix_intensity"], df["neso_forecast"])
    df["target"], df["target_source"] = q.fill_target(df["neso_actual"].mask(bad), df["fuel_mix_intensity"])
    df.loc[bad, "target_source"] = "glitch_" + df.loc[bad, "target_source"]

    df = df.join(wx).join(wxda)
    df.index.name = "time"
    return df


def checks(df, raw_genmix_index):
    rep = {}
    rep["period"] = [str(df.index.min()), str(df.index.max())]
    rep["rows"] = len(df)
    rep["missing_timestamps"] = len(q.missing_timestamps(df.index))
    rep["duplicate_timestamps"] = q.duplicate_count(raw_genmix_index)
    rep["target_summary"] = q.summary(df["target"])
    rep["target_out_of_range"] = int(q.out_of_range(df["target"]).size)
    rep["target_sudden_jumps_gt100"] = int(q.sudden_jumps(df["target"]).size)

    rep["target_source_counts"] = df["target_source"].value_counts().to_dict()
    lag, scores = q.best_alignment_lag(df["target"], df["fuel_mix_intensity"])
    rep["target_vs_fuel_mix"] = {
        "best_lag_steps": lag,
        "corr_at_lag0": round(scores[0], 4),
        "mae": round(float((df.target - df.fuel_mix_intensity).abs().mean()), 2),
    }
    gap = (df["neso_file_intensity"] - df["neso_actual"]).abs().resample("YS").mean().round(2)
    rep["neso_file_vs_api_mae_by_year"] = {str(k.year): v for k, v in gap.items()}
    fc = df[["target", "neso_forecast"]].dropna()
    rep["neso_archived_forecast_mae"] = round(float((fc.target - fc.neso_forecast).abs().mean()), 2)

    miss = q.missing_report(df)
    groups = {
        "target": ["target"],
        "carbon_api": ["neso_forecast", "neso_actual"],
        "weather_short_range": [c for c in df if c.startswith("wx_")],
        "weather_day_ahead": [c for c in df if c.startswith("wxda_")],
    }
    rep["missing_pct_by_group"] = {k: round(float(miss.loc[v, "missing_pct"].mean()), 3) for k, v in groups.items()}
    da = df.loc[df.index >= df[groups["weather_day_ahead"]].first_valid_index(), groups["weather_day_ahead"]]
    rep["weather_day_ahead_available_from"] = str(da.index.min())
    rep["weather_day_ahead_missing_pct_within_coverage"] = round(float(da.isna().mean().mean() * 100), 3)
    return rep


def write_report(rep):
    lines = ["# Phase 1 data quality report", "",
             f"Generated: {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC", "",
             "| Check | Result |", "|---|---|"]
    for k, v in rep.items():
        lines.append(f"| {k} | {json.dumps(v) if isinstance(v, (dict, list)) else v} |")
    (REPORTS / "phase1_data_quality.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (REPORTS / "phase1_data_quality.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")


def data_dictionary(df):
    desc = {
        "target": "Half-hourly GB carbon intensity, gCO2/kWh (Carbon Intensity API actual, gaps filled)",
        "target_source": "api, interpolated (gap up to 3 h), fuel_mix (longer gap), glitch_* (bad API value replaced); evaluate on api rows only",
        "neso_file_intensity": "carbon_intensity column of the NESO historic file (inconsistent from March 2026, not used)",
        "fuel_mix_intensity": "Intensity reconstructed from NESO fuel shares with factors fitted to the API actual",
        "neso_forecast": "NESO published forecast from the Carbon Intensity API (latest issued, not fixed lead)",
        "neso_actual": "NESO estimated actual intensity from the Carbon Intensity API",
    }
    rows = []
    for c in df.columns:
        if c.startswith("gen_"):
            d = f"Outturn generation/share for {c[4:]} (known only after the fact)"
        elif c.startswith(("wx_", "wxda_")):
            site, var = c.split("_", 1)[1].split("__")
            kind = "short-range archived forecast" if c.startswith("wx_") else "day-ahead forecast"
            d = f"{var} at {site} ({kind}, interpolated to 30 min)"
        else:
            d = desc.get(c, "")
        rows.append(f"| {c} | {df[c].dtype} | {d} |")
    text = "# Data dictionary\n\n| Column | Type | Description |\n|---|---|---|\n" + "\n".join(rows) + "\n"
    (REPORTS / "data_dictionary.md").write_text(text, encoding="utf-8")


def run():
    raw_index = pd.read_parquet(INTERIM / "neso_generation_mix.parquet").index
    df = build()
    df.to_parquet(OUT)
    rep = checks(df, raw_index)
    write_report(rep)
    data_dictionary(df)
    print(f"Dataset: {df.shape[0]:,} rows x {df.shape[1]} columns -> {OUT.name}")
    print(json.dumps(rep, indent=2))
    return df


if __name__ == "__main__":
    run()
