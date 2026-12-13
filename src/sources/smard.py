"""SMARD, the Bundesnetzagentur's market data portal: hourly load for Germany.

The chart API serves each series in weekly files that start on Monday 00:00,
German time. Timestamps are milliseconds since 1970 (UTC); hours not yet
published come back empty and are dropped.

Each weekly file is kept on disk as downloaded. A file is fetched again only if
it is recent, because SMARD can still correct the latest weeks.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd
import requests

from src import config as cfg

REFRESH = pd.Timedelta(days=28)   # weeks younger than this are fetched again
TIMEOUT = 30


def _get(url: str) -> dict:
    for attempt in range(5):
        try:
            r = requests.get(url, timeout=TIMEOUT)
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))
    raise AssertionError("unreachable")


def _weeks(filter_id: int) -> list[int]:
    """Start times (ms) of every weekly file SMARD has for this series."""
    return _get(f"{cfg.SMARD_URL}/{filter_id}/DE/index_hour.json")["timestamps"]


def pull(name: str, start: pd.Timestamp = cfg.START, end: pd.Timestamp = cfg.END,
         root: Path = cfg.SMARD_RAW, now: pd.Timestamp | None = None) -> int:
    """Download the weekly files that overlap [start, end). Returns how many were fetched."""
    filter_id = cfg.SMARD_SERIES[name]
    folder = root / name
    folder.mkdir(parents=True, exist_ok=True)
    now = pd.Timestamp.now(tz="UTC") if now is None else now
    fetched = 0
    for ms in _weeks(filter_id):
        week = pd.Timestamp(ms, unit="ms", tz="UTC")
        if week >= end or week + pd.Timedelta(days=8) <= start:
            continue
        path = folder / f"{ms}.json"
        if path.exists() and week + pd.Timedelta(days=7) < now - REFRESH:
            continue
        url = f"{cfg.SMARD_URL}/{filter_id}/DE/{filter_id}_DE_hour_{ms}.json"
        path.write_text(json.dumps(_get(url)))
        fetched += 1
        time.sleep(0.2)                       # be polite: no published limit, keep it light
    return fetched


def load(name: str, start: pd.Timestamp = cfg.START, end: pd.Timestamp = cfg.END,
         root: Path = cfg.SMARD_RAW) -> pd.Series:
    """One series from the files on disk: hourly, UTC, unpublished hours dropped."""
    rows = []
    for path in sorted((root / name).glob("*.json")):
        rows += json.loads(path.read_text())["series"]
    s = pd.Series({ms: v for ms, v in rows if v is not None}, dtype="float64")
    s.index = pd.to_datetime(s.index, unit="ms", utc=True)
    s = s.sort_index()
    s.name = name
    return s[(s.index >= start) & (s.index < end)]
