"""The clock, the holiday flags and the download plan."""

from datetime import date

import pandas as pd

from src import config as cfg
from src import data
from src.sources import open_meteo


def test_window_is_whole_german_days():
    idx = data.hours()
    assert idx[0] == pd.Timestamp("2015-12-31 23:00", tz="UTC")     # 1 Jan 2016, 00:00 in Germany
    assert idx[-1] == pd.Timestamp("2026-11-30 22:00", tz="UTC")    # 30 Nov 2026, 23:00 in Germany
    assert (idx[1:] - idx[:-1] == pd.Timedelta(hours=1)).all()


def test_team_clock_is_one_hour_later():
    df = pd.DataFrame({"load_mwh": [1.0, 2.0]}, index=data.hours()[:2])
    for r in cfg.TEAM_REGIONS:
        for v in cfg.WEATHER_VARS:
            df[f"{r}_{v}"] = 0.0
    t = data.team_frame(df)
    assert t["timestamp"].iloc[0] == pd.Timestamp("2016-01-01 00:00", tz="UTC")
    assert "grid_load__mwh" in t and "clustera_temperature_2m" in t


def test_holiday_flags_follow_the_german_date():
    idx = pd.DatetimeIndex(["2024-12-24 12:00", "2024-12-25 12:00", "2024-12-26 23:00",
                            "2024-05-10 12:00", "2024-12-27 12:00"], tz="UTC")
    f = data.team_holiday_flags(idx)
    assert f["is_pre_holiday"].tolist() == [1, 1, 0, 0, 0]
    assert f["is_holiday"].tolist() == [0, 1, 0, 0, 0]       # 26 Dec 23:00 UTC is already 27 Dec in Germany
    assert f["is_post_holiday"].tolist() == [0, 0, 1, 1, 1]  # 9 May 2024: Ascension Day
    assert f["is_bridge_day"].tolist() == [0, 0, 1, 1, 1]    # Fridays after a holiday


def test_open_meteo_call_weight_matches_its_published_examples():
    assert open_meteo.call_weight(14, 15) == 1.5
    assert open_meteo.call_weight(28, 15) == 3.0
    assert open_meteo.call_weight(1, 7) == 1.0


def test_weather_requests_cover_the_window_with_a_day_to_spare():
    chunks = open_meteo._chunks(cfg.START, cfg.END)
    assert chunks[0][1] == cfg.START and chunks[-1][2] == cfg.END - pd.Timedelta(hours=1)
    first, last, days = open_meteo._request_days(*chunks[1][1:])
    assert (first, last) == ("2015-12-31", "2017-01-01") and days == 368


def test_day_types_follow_the_german_calendar():
    from src import features
    hours = pd.DatetimeIndex(["2025-12-24 23:30", "2025-12-27 12:00", "2025-12-28 12:00",
                              "2025-12-29 12:00", "2025-12-31 23:30"], tz="UTC")
    # 00:30 on 25 Dec and 00:30 on 1 Jan in Germany are holidays; 27/28/29 Dec are Sat/Sun/Mon
    assert features.day_types(hours).tolist() == ["holiday", "Saturday", "Sunday", "workday", "holiday"]


def test_team_points_ask_for_the_team_cells():
    assert set(cfg.TEAM_CELLS) == set(cfg.TEAM_POINTS)
    p = open_meteo._params(47.5, 15.0, 2020, "2020-01-01", "2020-01-02")
    assert (p["latitude"], p["longitude"], p["elevation"]) == (47.486816, 15.073892, 1084.0)
    early = open_meteo._params(47.5, 15.0, 2016, "2016-01-01", "2016-01-02")   # before 2017: the point itself
    assert (early["latitude"], early["longitude"]) == (47.5, 15.0) and "elevation" not in early
    other = open_meteo._params(52.0, 13.5, 2020, "2020-01-01", "2020-01-02")  # not a team point
    assert (other["latitude"], other["longitude"]) == (52.0, 13.5) and "elevation" not in other
