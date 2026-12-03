from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"
REPORTS = ROOT / "reports"

START = pd.Timestamp("2022-01-01", tz="UTC")
# day-ahead forecasts in the Open-Meteo Previous Runs API only exist from about March 2024
PREVIOUS_RUNS_START = pd.Timestamp("2024-03-01", tz="UTC")

NESO_GENMIX_URL = (
    "https://api.neso.energy/dataset/88313ae5-94e4-4ddc-a790-593554d8c6b9/resource/"
    "f93d1835-75bc-43e5-84ad-12472b180a98/download/df_fuel_ckan.csv"
)
CI_API = "https://api.carbonintensity.org.uk"
OM_HIST_FORECAST = "https://historical-forecast-api.open-meteo.com/v1/forecast"
OM_PREVIOUS_RUNS = "https://previous-runs-api.open-meteo.com/v1/forecast"

WEATHER_VARS = ["temperature_2m", "wind_speed_100m", "shortwave_radiation", "cloud_cover"]

# Sites chosen to cover the main GB wind zones (onshore Scotland, North Sea and Irish Sea
# offshore clusters), the solar belt in the south, and the big demand centres.
SITES = {
    "inverness": (57.48, -4.22),
    "edinburgh": (55.95, -3.19),
    "dogger_bank": (54.75, 1.90),
    "hornsea": (53.90, 1.80),
    "east_anglia_offshore": (52.60, 2.30),
    "irish_sea": (53.50, -3.60),
    "hampshire": (51.10, -1.30),
    "cornwall": (50.40, -4.90),
    "cambridgeshire": (52.30, 0.00),
    "london": (51.51, -0.12),
    "birmingham": (52.48, -1.90),
    "manchester": (53.48, -2.24),
}

for p in (RAW, INTERIM, PROCESSED, REPORTS):
    p.mkdir(parents=True, exist_ok=True)
