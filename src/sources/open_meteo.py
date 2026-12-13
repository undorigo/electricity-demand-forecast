"""Open-Meteo's historical weather archive: hourly weather at one grid point.

Why the download is paced
-------------------------
The free tier allows 600 calls a minute, 5,000 an hour and 10,000 a day, and a
long request counts as many calls: one per 14 days of data, times the number of
variables divided by 10 when there are more than 10. One point over 2016–2026
counts as about 285 calls. The team asked for all of it in one go and was cut off
after 10 points; its script then skipped 18 points without stopping.

So this module fetches one year of one point at a time, keeps each on disk,
waits between requests to stay under the hourly limit, and stops with an error
instead of skipping. Run it again and it continues where it stopped.
"""

from __future__ import annotations

import math
import time
from pathlib import Path

import pandas as pd
import requests

from src import config as cfg

HOURLY_BUDGET = 4_500          # calls per hour we allow ourselves (limit: 5,000)
DAILY_BUDGET = 9_000           # calls per run (limit: 10,000 a day)
TIMEOUT = 120


class RateLimited(RuntimeError):
    """Open-Meteo refused a request. Wait, then run the pull again: it resumes."""


def call_weight(days: int, n_vars: int) -> float:
    """How many calls Open-Meteo counts for one request (its published rule)."""
    return max(1.0, n_vars / 10) * max(1.0, days / 14)


def _path(root: Path, lat: float, lon: float, year: int) -> Path:
    return root / cfg.point_name(lat, lon) / f"{year}.parquet"


def _chunks(start: pd.Timestamp, end: pd.Timestamp) -> list[tuple[int, pd.Timestamp, pd.Timestamp]]:
    """One request per calendar year (UTC), clipped to [start, end): first and last hour."""
    last = end - pd.Timedelta(hours=1)
    out = []
    for year in range(start.year, last.year + 1):
        a = max(start, pd.Timestamp(f"{year}-01-01", tz="UTC"))
        b = min(last, pd.Timestamp(f"{year}-12-31 23:00", tz="UTC"))
        out.append((year, a, b))
    return out


def _request_days(a: pd.Timestamp, b: pd.Timestamp) -> tuple[str, str, int]:
    """The dates to ask for: one extra day on each side.

    The archive returns different values for the last day of a request than
    for the same day inside a longer request (checked December 2026: 31 Dec 2016
    at 47.5N 6.0E). The team's download matches the longer request, so every
    request runs a day past the hours it keeps.
    """
    first = (a - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    last = (b + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    return first, last, (pd.Timestamp(last) - pd.Timestamp(first)).days + 1


def _params(lat: float, lon: float, year: int, first: str, last: str) -> dict:
    """The request for one point-year. A team point asks for its pinned cell from 2017 (cfg.TEAM_CELLS)."""
    where = {"latitude": lat, "longitude": lon}
    if (lat, lon) in cfg.TEAM_CELLS and year >= cfg.TEAM_CELLS_FROM:
        cell_lat, cell_lon, metres = cfg.TEAM_CELLS[(lat, lon)]
        where = {"latitude": cell_lat, "longitude": cell_lon, "elevation": metres}
    return {
        **where,
        "start_date": first, "end_date": last,
        "hourly": ",".join(cfg.WEATHER_VARS),
        "wind_speed_unit": cfg.WIND_UNIT,
        "timezone": "GMT",
    }


def _fetch(lat: float, lon: float, year: int, first: str, last: str) -> pd.DataFrame:
    params = _params(lat, lon, year, first, last)
    for attempt in range(4):
        r = requests.get(cfg.WEATHER_URL, params=params, timeout=TIMEOUT)
        if r.status_code == 429:
            raise RateLimited(r.text[:200])
        if r.ok:
            hourly = r.json()["hourly"]
            df = pd.DataFrame(hourly)
            df.index = pd.to_datetime(df.pop("time"), utc=True)
            df.index.name = "timestamp"
            return df
        if attempt == 3:
            r.raise_for_status()
        time.sleep(30 * (attempt + 1))
    raise AssertionError("unreachable")


def pull(points=cfg.GRID, start: pd.Timestamp = cfg.START, end: pd.Timestamp = cfg.END,
         root: Path = cfg.WEATHER_RAW, budget: float = DAILY_BUDGET, log=print) -> float:
    """Fetch every missing point-year. Returns the calls used. Stops at `budget`."""
    pace = 3600 / HOURLY_BUDGET                  # seconds to wait per call counted
    used = 0.0
    todo = [(lat, lon, *c) for lat, lon in points for c in _chunks(start, end)
            if not _path(root, lat, lon, c[0]).exists()]
    log(f"{len(todo)} point-years to fetch")
    for i, (lat, lon, year, a, b) in enumerate(todo, 1):
        first, last, days = _request_days(a, b)
        weight = call_weight(days, len(cfg.WEATHER_VARS))
        if used + weight > budget:
            log(f"Stopped at the budget of {budget:,.0f} calls. Run again later to continue.")
            return used
        t0 = time.monotonic()
        df = _fetch(lat, lon, year, first, last)
        df = df[(df.index >= a) & (df.index <= b)]
        path = _path(root, lat, lon, year)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path)
        used += weight
        log(f"[{i}/{len(todo)}] {cfg.point_name(lat, lon)} {year}: {len(df):,} hours, "
            f"{weight:.0f} calls, {used:,.0f} used")
        time.sleep(max(0.0, weight * pace - (time.monotonic() - t0)))
    return used


def load(lat: float, lon: float, start: pd.Timestamp = cfg.START, end: pd.Timestamp = cfg.END,
         root: Path = cfg.WEATHER_RAW) -> pd.DataFrame:
    """One point's hourly weather from disk, UTC. Raises if any year is missing."""
    parts = []
    for year, _, _ in _chunks(start, end):
        path = _path(root, lat, lon, year)
        if not path.exists():
            raise FileNotFoundError(f"{path} is missing: run `just pull` first")
        parts.append(pd.read_parquet(path))
    df = pd.concat(parts).sort_index()
    return df[(df.index >= start) & (df.index < end)]


def calls_needed(points=cfg.GRID, start: pd.Timestamp = cfg.START,
                 end: pd.Timestamp = cfg.END) -> float:
    days = [_request_days(a, b)[2] for _, a, b in _chunks(start, end)]
    return len(points) * sum(call_weight(d, len(cfg.WEATHER_VARS)) for d in days)


def hours_needed(calls: float) -> float:
    return math.ceil(calls / HOURLY_BUDGET * 10) / 10
