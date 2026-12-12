"""Settings every module shares: paths, the data window, the split, the weather grid.

Each value is a decision made once. Changing one changes every number built on it.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

# ── Paths ─────────────────────────────────────────────────────────────────────
# Resolved from this file, so code behaves the same from the root, a notebook or a test.

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"                          # as downloaded, never edited
SMARD_RAW = RAW / "smard"
WEATHER_RAW = RAW / "open_meteo"
DATASET = DATA / "modeling_dataset.csv"     # the one file the models read
SAMPLE = DATA / "sample" / "modeling_dataset_2025.csv.gz"
REPORTS = ROOT / "reports"

# ── Time ──────────────────────────────────────────────────────────────────────
# Everything is stored in UTC, where no hour is missing or doubled.
# The window is given in German days: 1 January 2016 to 30 November 2026.

TZ = "Europe/Berlin"
START = pd.Timestamp("2016-01-01", tz=TZ).tz_convert("UTC")
END = pd.Timestamp("2026-12-01", tz=TZ).tz_convert("UTC")      # exclusive

# ── The team's setup, kept to reproduce its results ──────────────────────────
# The team's files label each hour one hour later than UTC: both the load export
# and the weather download ran on German winter time (UTC+1) all year round.
# Load and weather carry the same offset, so they line up with each other.
# `data.team_frame()` applies it again, so the team's code sees the same rows.

TEAM_CLOCK_OFFSET = pd.Timedelta(hours=1)
TEAM_LAST_LABEL = pd.Timestamp("2026-02-28 23:00", tz="UTC")    # end of the team's merged file
TEAM_SPLIT = pd.Timestamp("2024-01-01", tz="UTC")              # train before, test from here
TEAM_TEST_END = pd.Timestamp("2026-02-01", tz="UTC")           # exclusive

# ── SMARD (Bundesnetzagentur) ─────────────────────────────────────────────────
# Filter ids of the public chart API, hourly, region DE.

SMARD_URL = "https://www.smard.de/app/chart_data"
SMARD_SERIES = {
    "load": 410,             # Stromverbrauch: Gesamt (Netzlast), MWh per hour
    "load_forecast": 411,    # the grid operators' own day-ahead forecast of it
}

# ── Open-Meteo weather ────────────────────────────────────────────────────────
# The team's grid: 1.5° steps over Germany's bounding box, 42 points. Many lie
# outside Germany or at sea; the box was never trimmed.

WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"
GRID_LATS = (47.5, 49.0, 50.5, 52.0, 53.5, 55.0)
GRID_LONS = (6.0, 7.5, 9.0, 10.5, 12.0, 13.5, 15.0)
GRID = tuple((lat, lon) for lat in GRID_LATS for lon in GRID_LONS)

# The seven variables the team's model uses. The team downloaded six more
# (wind directions, air pressure, three further radiation measures); no model read them.
WEATHER_VARS = (
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_speed_100m",
    "shortwave_radiation",
    "precipitation",
    "cloud_cover",
)
WIND_UNIT = "ms"             # the team's files hold wind speed in m/s

# The team's download reached 24 of the 42 points; Open-Meteo's rate limit stopped
# the other 18. The team then grouped the 24 into three regions (k-means on their
# climate), and the model averages the three regions. This table is that grouping,
# copied from the team's output, so the reproduction does not depend on k-means.
TEAM_REGIONS = {
    "a": ((55.0, 6.0), (55.0, 7.5), (55.0, 13.5), (55.0, 15.0)),
    "b": ((53.5, 6.0), (53.5, 7.5), (53.5, 9.0), (53.5, 10.5), (53.5, 12.0),
          (53.5, 13.5), (53.5, 15.0), (55.0, 9.0), (55.0, 10.5), (55.0, 12.0)),
    "c": ((47.5, 6.0), (47.5, 7.5), (47.5, 9.0), (47.5, 10.5), (47.5, 12.0),
          (47.5, 13.5), (47.5, 15.0), (49.0, 6.0), (49.0, 7.5), (49.0, 9.0)),
}
TEAM_POINTS = tuple(p for pts in TEAM_REGIONS.values() for p in pts)


def point_name(lat: float, lon: float) -> str:
    return f"{lat:.1f}N_{lon:.1f}E"
