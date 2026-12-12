"""The features only use what is known when the forecast is made."""

import numpy as np
import pandas as pd
import pytest

from src import config as cfg
from src import features


def frame(n=600, start="2023-12-20"):
    """A small team-layout frame with made-up values."""
    rng = np.random.default_rng(0)
    ts = pd.date_range(start, periods=n, freq="h", tz="UTC")
    df = pd.DataFrame({"timestamp": ts, "grid_load__mwh": 50_000 + rng.normal(0, 5_000, n)})
    for r in features.REGIONS:
        for v in cfg.WEATHER_VARS:
            df[f"{r}_{v}"] = rng.normal(10, 5, n)
    return df


def test_target_is_load_24_hours_later():
    df = features.team_features(frame())
    assert np.allclose(df[features.TARGET][:-24], df["grid_load__mwh"][24:])


def test_lags_look_back():
    df = features.team_features(frame())
    assert np.allclose(df["target_lag24"][24:], df["grid_load__mwh"][:-24])
    assert np.allclose(df["target_lag168"][168:], df["grid_load__mwh"][:-168])


def test_no_feature_reads_the_future():
    """Change every value after hour t: no feature of hour t may move."""
    base = frame()
    t = 300
    changed = base.copy()
    cols = [c for c in base.columns if c != "timestamp"]
    changed.loc[t + 1:, cols] = changed.loc[t + 1:, cols] * 1.5 + 7
    a = features.team_features(base).loc[t, features.TEAM_FEATURES]
    b = features.team_features(changed).loc[t, features.TEAM_FEATURES]
    pd.testing.assert_series_equal(a, b)


def test_a_missing_hour_is_refused():
    df = frame().drop(index=100)
    with pytest.raises(ValueError, match="gap-free"):
        features.team_features(df)


def test_split_keeps_test_hours_out_of_training():
    s = features.team_split(features.team_features(frame()))
    assert s.ts_train.max() < cfg.TEAM_SPLIT <= s.ts_test.min()
