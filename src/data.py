"""From the downloads to the modeling dataset, and from there to the team's layout.

`build()` makes the modeling dataset: one row per hour in UTC, with
  - load_mwh: Germany's electricity demand (grid load) that hour, from SMARD
  - load_forecast_mwh: the grid operators' own day-ahead forecast of it, from SMARD
  - {region}_{variable}: weather averaged over the points of one region, from Open-Meteo

Calendar and holiday flags are not stored: they follow from the timestamp and
are made in features.py, next to the other inputs the model sees.

`team_frame()` turns the dataset into the table the team's model code expects.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import holidays
import pandas as pd

from src import config as cfg
from src.sources import open_meteo, smard


def pull(points=cfg.GRID, log=print) -> None:
    """Download everything the dataset needs. Safe to re-run: it continues where it stopped."""
    for name in cfg.SMARD_SERIES:
        n = smard.pull(name)
        log(f"SMARD {name}: {n} weekly files fetched")
    open_meteo.pull(points, log=log)


def hours(start: pd.Timestamp = cfg.START, end: pd.Timestamp = cfg.END) -> pd.DatetimeIndex:
    """Every hour in [start, end), UTC: the dataset's index."""
    return pd.date_range(start, end, freq="h", inclusive="left", name="timestamp")


def region_weather(regions: dict = cfg.TEAM_REGIONS, **kw) -> pd.DataFrame:
    """Each variable averaged over the points of each region: columns `{region}_{variable}`."""
    out = {}
    for region, points in regions.items():
        frames = [open_meteo.load(lat, lon, **kw) for lat, lon in points]
        for var in cfg.WEATHER_VARS:
            out[f"{region}_{var}"] = pd.concat([f[var] for f in frames], axis=1).mean(axis=1)
    return pd.DataFrame(out)


def build(start: pd.Timestamp = cfg.START, end: pd.Timestamp = cfg.END) -> pd.DataFrame:
    df = pd.DataFrame(index=hours(start, end))
    df["load_mwh"] = smard.load("load", start, end)
    df["load_forecast_mwh"] = smard.load("load_forecast", start, end)
    df = df.join(region_weather(start=start, end=end))
    return df


def write(df: pd.DataFrame, path: Path = cfg.DATASET) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = df.copy()
    out.index = out.index.strftime("%Y-%m-%dT%H:%MZ")
    out.index.name = "timestamp"
    out.to_csv(path, float_format="%.4f")
    return path


def read(path: Path = cfg.DATASET) -> pd.DataFrame:
    df = pd.read_csv(path, index_col="timestamp")
    df.index = pd.to_datetime(df.index, utc=True)
    return df


def write_sample(df: pd.DataFrame, path: Path = cfg.SAMPLE) -> Path:
    """One German calendar year of the dataset (2025), compressed: enough to explore, not to train."""
    a = pd.Timestamp("2025-01-01", tz=cfg.TZ)
    b = pd.Timestamp("2026-01-01", tz=cfg.TZ)
    part = df[(df.index >= a) & (df.index < b)].round(2)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = part.copy()
    out.index = out.index.strftime("%Y-%m-%dT%H:%MZ")
    out.index.name = "timestamp"
    out.to_csv(path, compression={"method": "gzip", "mtime": 0})
    return path


def read_any() -> pd.DataFrame:
    """The full dataset if it was built, otherwise the one-year sample. Says which."""
    if cfg.DATASET.exists():
        df = read(cfg.DATASET)
        print(f"Full dataset: {len(df):,} hours")
    else:
        df = read(cfg.SAMPLE)
        print(f"Sample only (2025, {len(df):,} hours): run `just pull` and `just dataset` for the full data")
    return df


# ── The team's layout ─────────────────────────────────────────────────────────

def team_frame(df: pd.DataFrame) -> pd.DataFrame:
    """The dataset as the team's merged file held it: same labels, names and flags.

    - Labels move one hour later (cfg.TEAM_CLOCK_OFFSET) and end where the team's file ended.
    - Columns get the team's names.
    - The four holiday flags are made the team's way: nationwide holidays only,
      for the German date of each label.
    """
    t = df.copy()
    t.index = t.index + cfg.TEAM_CLOCK_OFFSET
    t = t[t.index <= cfg.TEAM_LAST_LABEL]
    t = t.rename(columns={"load_mwh": "grid_load__mwh"})
    t = t.rename(columns={f"{r}_{v}": f"cluster{r}_{v}"
                          for r in cfg.TEAM_REGIONS for v in cfg.WEATHER_VARS})
    t = t.join(team_holiday_flags(t.index))
    t.index.name = "timestamp"
    return t.reset_index()


def team_holiday_flags(index: pd.DatetimeIndex) -> pd.DataFrame:
    de = holidays.Germany(years=range(index.min().year - 1, index.max().year + 2))
    local = index.tz_convert(cfg.TZ)
    dates = pd.Series(local.date, index=index)
    one = timedelta(days=1)
    flags = pd.DataFrame(index=index)
    flags["is_holiday"] = dates.map(lambda d: d in de)
    flags["is_pre_holiday"] = dates.map(lambda d: (d + one) in de)
    flags["is_post_holiday"] = dates.map(lambda d: (d - one) in de)
    weekday = pd.Series(local.weekday, index=index)
    flags["is_bridge_day"] = (((weekday == 4) & flags["is_post_holiday"])
                              | ((weekday == 0) & flags["is_pre_holiday"]))
    return flags.astype(int)
