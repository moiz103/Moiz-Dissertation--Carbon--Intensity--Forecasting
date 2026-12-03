import numpy as np
import pandas as pd

from src import metrics, split
from src.models import sarimax


def _tab(issues):
    rows = []
    for i in issues:
        for k in range(96):
            rows.append({"issue_time": i, "target_time": i + pd.Timedelta(minutes=30 * k), "step": k})
    return pd.DataFrame(rows)


def test_split_purges_rows_that_spill_into_next_period():
    vs, ts = pd.Timestamp("2024-01-10", tz="UTC"), pd.Timestamp("2024-01-20", tz="UTC")
    issues = pd.date_range("2024-01-05 12:00", "2024-01-25 12:00", freq="D", tz="UTC")
    out = split.assign(_tab(issues), vs, ts)
    assert (out.loc[out.split == "train", "target_time"] < vs).all()
    assert (out.loc[out.split == "val", "target_time"] < ts).all()
    assert set(out.split) == {"train", "val", "test"}


def test_scores_known_values():
    s = metrics.scores([100, 200, np.nan], [110, 180, 5])
    assert s["n"] == 2 and s["MAE"] == 15 and abs(s["RMSE"] - np.sqrt(250)) < 1e-9
    assert abs(s["MAPE"] - 10) < 1e-9


def test_fourier_has_daily_period():
    t = pd.date_range("2024-01-01", periods=97, freq="30min", tz="UTC")
    f = sarimax.fourier(t)
    assert np.allclose(f.iloc[0][["d_sin1", "d_cos1"]], f.iloc[48][["d_sin1", "d_cos1"]])
    assert not np.allclose(f.iloc[0]["w_sin1"], f.iloc[48]["w_sin1"])


def test_diebold_mariano_detects_clearly_better_model():
    from src.evaluate import diebold_mariano
    rng = np.random.default_rng(3)
    issue = np.repeat(np.arange(200), 96)
    good = rng.normal(0, 10, issue.size)
    bad = rng.normal(0, 20, issue.size)
    r = diebold_mariano(good, bad, issue)
    assert r["mean_diff"] < 0 and r["p"] < 0.001
    same = diebold_mariano(good, good + rng.normal(0, 0.01, issue.size), issue)
    assert same["p"] > 0.01
