import numpy as np
import pandas as pd
import pytest

from src import features as f
from src.config import SITES, WEATHER_VARS


@pytest.fixture(scope="module")
def toy():
    idx = pd.date_range("2024-03-01", "2024-03-25", freq="30min", tz="UTC")
    # target equals minutes since start, so any value reveals exactly which time it came from
    minutes = ((idx - idx[0]).total_seconds() / 60).to_numpy()
    cols = {"target": minutes, "target_source": "api", "neso_forecast": minutes}
    cols.update({f"gen_{g}": minutes for g in f.GEN_SHARES})
    for s in SITES:
        for v in WEATHER_VARS:
            cols[f"wx_{s}__{v}"] = minutes
            for d in (1, 2):
                cols[f"wxda_{s}__{v}_previous_day{d}"] = minutes + d * 1_000_000
    df = pd.DataFrame(cols, index=idx)
    return df


@pytest.mark.parametrize("mode", ["short_range", "day_ahead"])
def test_no_lag_feature_is_from_after_issue(toy, mode):
    tab = f.build_table(toy, mode)
    issue_min = ((tab.issue_time - toy.index[0]).dt.total_seconds() / 60).to_numpy()
    for c in ["y_last", "y_mean_3h", "y_mean_24h", "y_lag_48h", "y_lag_7d", "y_same_time_mean_2to7d",
              "share_wind_last", "share_gas_last"]:
        assert (tab[c].to_numpy() <= issue_min - 30).all(), c


def test_shape_and_horizons(toy):
    tab = f.build_table(toy, "short_range")
    assert tab.groupby("issue_time").size().eq(f.STEPS).all()
    assert tab.horizon_h.min() == 0.5 and tab.horizon_h.max() == 48
    assert (tab.target_time - tab.issue_time).max() == pd.Timedelta(hours=47, minutes=30)
    assert (tab.issue_time.dt.hour == f.ISSUE_HOUR).all()


def test_day_ahead_uses_right_previous_run(toy):
    tab = f.build_table(toy, "day_ahead")
    near = tab[tab.horizon_h <= 24]["wind_offshore"]
    far = tab[tab.horizon_h > 24]["wind_offshore"]
    assert ((near > 1_000_000) & (near < 2_000_000)).all()
    assert (far > 2_000_000).all()


def test_wind_power_proxy_curve():
    v = pd.Series([0, 3, 7.5, 12, 20, 26.0])
    p = f.wind_power_proxy(v)
    assert p.iloc[0] == 0 and p.iloc[1] == 0 and p.iloc[3] == 1 and p.iloc[4] == 1 and p.iloc[5] == 0
    assert 0 < p.iloc[2] < 1
