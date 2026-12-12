"""What the model sees: the team's features, unchanged, and the split.

The forecast is made at hour t for hour t + 24. Every feature describes hour t
or earlier, so the model only uses what is known when the forecast is made.
Lags count rows, so they need a gap-free hourly index: `check_hourly` makes sure.
"""

from __future__ import annotations

from dataclasses import dataclass

import holidays
import pandas as pd

from src import config as cfg

TARGET = "target_t24"                       # load 24 hours after the row's hour

TEAM_BASE = ["hour", "dayofweek", "month", "grid_load__mwh", "target_lag24", "target_lag168"]
TEAM_WEATHER = ["temp_avg", "temp_sq", "hdd", "wind_avg_10m", "wind_avg_100m",
                "solar_avg", "cloud_avg", "precip_avg", "humidity_avg"]
TEAM_HOLIDAYS = ["is_holiday", "is_pre_holiday", "is_post_holiday", "is_bridge_day"]
TEAM_FEATURES = TEAM_BASE + TEAM_WEATHER    # the committed final model: 15 features

REGIONS = ("clustera", "clusterb", "clusterc")


def check_hourly(ts: pd.Series) -> None:
    """Raise unless the timestamps are sorted, unique and exactly one hour apart."""
    steps = ts.diff().dropna()
    if not (steps == pd.Timedelta(hours=1)).all():
        bad = ts[1:][steps != pd.Timedelta(hours=1)].head(3).tolist()
        raise ValueError(f"index is not gap-free hourly, e.g. at {bad}")


def team_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Notebook 04's feature code, step by step, on a frame from `data.team_frame`."""
    df = frame.sort_values("timestamp").reset_index(drop=True)
    check_hourly(df["timestamp"])

    # Calendar of hour t (on the team's clock: UTC + 1 hour all year)
    df["hour"] = df["timestamp"].dt.hour
    df["dayofweek"] = df["timestamp"].dt.dayofweek
    df["month"] = df["timestamp"].dt.month

    # Weather: the three regions averaged, plus two temperature shapes
    def avg(var: str) -> pd.Series:
        return df[[f"{r}_{var}" for r in REGIONS]].mean(axis=1)

    df["temp_avg"] = avg("temperature_2m")
    df["temp_sq"] = df["temp_avg"] ** 2
    df["hdd"] = (17 - df["temp_avg"]).clip(lower=0)          # heating degrees below 17 °C
    df["wind_avg_10m"] = avg("wind_speed_10m")
    df["wind_avg_100m"] = avg("wind_speed_100m")
    df["solar_avg"] = avg("shortwave_radiation")
    df["cloud_avg"] = avg("cloud_cover")
    df["precip_avg"] = avg("precipitation")
    df["humidity_avg"] = avg("relative_humidity_2m")

    # Load 24 and 168 hours before t, and the target: load 24 hours after t
    df["target_lag24"] = df["grid_load__mwh"].shift(24)
    df["target_lag168"] = df["grid_load__mwh"].shift(168)
    df[TARGET] = df["grid_load__mwh"].shift(-24)
    return df[df["timestamp"] < cfg.TEAM_TEST_END].reset_index(drop=True)


def day_types(hours_utc: pd.DatetimeIndex) -> pd.Series:
    """For each hour, the kind of German day it falls on: workday, Saturday, Sunday or holiday.

    Holiday means a nationwide public holiday (as in the team's flags) on any weekday.
    """
    local = hours_utc.tz_convert(cfg.TZ)
    de = holidays.Germany(years=range(local.year.min(), local.year.max() + 1))
    kind = pd.Series("workday", index=hours_utc, name="day_type")
    kind[local.weekday == 5] = "Saturday"
    kind[local.weekday == 6] = "Sunday"
    kind[[d in de for d in local.date]] = "holiday"
    return kind


@dataclass
class Split:
    X_train: pd.DataFrame
    X_test: pd.DataFrame
    y_train: pd.Series
    y_test: pd.Series
    ts_train: pd.Series
    ts_test: pd.Series


def team_split(df: pd.DataFrame, features: list[str] = TEAM_FEATURES,
               split: pd.Timestamp = cfg.TEAM_SPLIT) -> Split:
    """Rows with every feature and the target; train before `split`, test from it."""
    df = df.dropna(subset=features + [TARGET]).reset_index(drop=True)
    train = (df["timestamp"] < split).to_numpy()

    def part(mask):
        rows = df[mask].reset_index(drop=True)
        return rows[features], rows[TARGET], rows["timestamp"]

    Xa, ya, ta = part(train)
    Xb, yb, tb = part(~train)
    return Split(Xa, Xb, ya, yb, ta, tb)
