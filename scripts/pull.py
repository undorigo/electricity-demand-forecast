"""Download what the dataset needs. `just pull` (the team's 24 weather points) or `just pull all` (42)."""

from __future__ import annotations

import sys

from src import config as cfg
from src import data
from src.sources import open_meteo


def main(argv=None) -> None:
    which = (argv or ["team"])[0]
    points = {"team": cfg.TEAM_POINTS, "all": cfg.GRID}[which]
    calls = open_meteo.calls_needed(points)
    print(f"Weather: {len(points)} points, about {calls:,.0f} Open-Meteo calls "
          f"(~{open_meteo.hours_needed(calls)} h at {open_meteo.HOURLY_BUDGET:,} calls an hour). "
          "Points already on disk are skipped.")
    data.pull(points)


if __name__ == "__main__":
    main(sys.argv[1:])
