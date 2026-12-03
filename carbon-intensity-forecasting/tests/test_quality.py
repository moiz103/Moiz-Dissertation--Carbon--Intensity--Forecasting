import numpy as np
import pandas as pd

from src.data import quality as q


def _idx(n, start="2024-01-01"):
    return pd.date_range(start, periods=n, freq="30min", tz="UTC")


def test_missing_timestamps_finds_gap():
    idx = _idx(10).delete([3, 4])
    assert len(q.missing_timestamps(idx)) == 2


def test_duplicates_counted():
    idx = _idx(5).append(_idx(1))
    assert q.duplicate_count(idx) == 1


def test_out_of_range_and_jumps():
    s = pd.Series([100, 120, -5, 900, 110], index=_idx(5))
    assert list(q.out_of_range(s)) == [-5, 900]
    assert len(q.sudden_jumps(pd.Series([100, 105, 300, 290], index=_idx(4)))) == 1


def test_alignment_detects_shift():
    rng = np.random.default_rng(0)
    a = pd.Series(rng.normal(size=500).cumsum(), index=_idx(500))
    lag, _ = q.best_alignment_lag(a, a.shift(-2))
    assert lag == 2
    lag0, _ = q.best_alignment_lag(a, a)
    assert lag0 == 0


def test_hourly_to_half_hourly_interpolates_and_respects_limit():
    idx = pd.date_range("2024-01-01", periods=10, freq="h", tz="UTC")
    df = pd.DataFrame({"x": [0, 2, 4, np.nan, np.nan, np.nan, np.nan, np.nan, 16, 18]}, index=idx)
    out = q.hourly_to_half_hourly(df, limit_hours=1)
    assert out.index.freq == "30min" or (out.index[1] - out.index[0]) == pd.Timedelta("30min")
    assert out.loc["2024-01-01 00:30", "x"] == 1
    # a five hour hole is longer than the limit, so part of it must stay missing
    assert out["x"].isna().sum() > 0


def test_fill_target_short_gap_interpolated_long_gap_uses_fallback():
    idx = _idx(20)
    s = pd.Series(np.arange(20, dtype=float) * 10, index=idx)
    s.iloc[2] = np.nan
    s.iloc[8:16] = np.nan
    fallback = pd.Series(999.0, index=idx)
    filled, source = q.fill_target(s, fallback, interp_limit=6)
    assert filled.iloc[2] == 20 and source.iloc[2] == "interpolated"
    assert (filled.iloc[8:16] == 999).all() and (source.iloc[8:16] == "fuel_mix").all()
    assert filled.notna().all()


def test_fuel_mix_intensity_recovers_known_factors():
    rng = np.random.default_rng(1)
    shares = pd.DataFrame(rng.dirichlet([1, 1, 1], size=300), columns=["gas", "wind", "coal"])
    ref = shares @ np.array([400.0, 0.0, 950.0])
    est = q.fuel_mix_intensity(shares, ref)
    assert np.allclose(est, ref, atol=1e-6)


def test_glitches_need_both_references_to_disagree():
    idx = _idx(4)
    actual = pd.Series([0, 100, 100, 40], index=idx, dtype=float)
    ref_a = pd.Series([90, 100, 200, 120], index=idx, dtype=float)
    ref_b = pd.Series([95, 100, 105, 125], index=idx, dtype=float)
    assert q.glitches(actual, ref_a, ref_b).tolist() == [True, False, False, True]
