from pathlib import Path

import numpy as np
import pandas as pd

from src import live


def test_best_windows_finds_cleanest_non_overlapping_blocks():
    t = pd.date_range("2026-01-01", periods=48, freq="30min", tz="UTC")
    v = np.full(48, 200.0)
    v[10:16] = 50
    v[30:36] = 80
    wins = live.best_windows(t, v, hours=3, top=2)
    assert wins[0]["start"] == t[10] and wins[0]["mean"] == 50
    assert wins[1]["start"] == t[30]
    assert wins[0]["end"] <= wins[1]["start"]


def test_best_windows_respects_bounds_and_short_windows():
    t = pd.date_range("2026-01-01", periods=48, freq="30min", tz="UTC")
    v = np.arange(48, dtype=float)
    wins = live.best_windows(t, v, hours=1, start=t[20], end=t[30], top=1)
    assert wins[0]["start"] == t[20]
    assert live.best_windows(t, v, hours=6, start=t[0], end=t[4]) == []


def test_app_renders_from_saved_forecast(monkeypatch):
    from streamlit.testing.v1 import AppTest
    cache = live.CACHE / "last_forecast.parquet"
    if not cache.exists():
        return
    tab = pd.read_parquet(cache)
    hist = pd.read_parquet(live.CACHE / "last_history.parquet")["y"]
    monkeypatch.setattr(live, "forecast", lambda now=None: (tab, hist, tab["issue_time"].iloc[0]))
    at = AppTest.from_file(str(Path(__file__).parents[1] / "app" / "streamlit_app.py"), default_timeout=120).run()
    assert not at.exception
    assert len(at.tabs) == 4
