"""Reading the downloads back from disk."""

import json

import pandas as pd

from src.sources import smard


def test_smard_files_become_one_utc_series(tmp_path):
    week = pd.Timestamp("2024-01-01", tz="Europe/Berlin").tz_convert("UTC")
    ms = int(week.timestamp() * 1000)
    hour = 3_600_000
    folder = tmp_path / "load"
    folder.mkdir()
    (folder / f"{ms}.json").write_text(json.dumps(
        {"series": [[ms, 50_000.0], [ms + hour, 49_000.0], [ms + 2 * hour, None]]}))
    s = smard.load("load", start=week, end=week + pd.Timedelta(days=7), root=tmp_path)
    assert s.index[0] == pd.Timestamp("2023-12-31 23:00", tz="UTC")   # midnight in Germany
    assert s.tolist() == [50_000.0, 49_000.0]                          # unpublished hour dropped
