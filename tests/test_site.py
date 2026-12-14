"""The project page shows what reports/ holds, and nothing typed in by hand."""

import re

from scripts import build_site
from src import config as cfg


def test_page_data_matches_the_reports():
    page = build_site.read()
    for key, value in build_site.from_reports().items():
        assert page[key] == value, f"docs/data.js is out of date at '{key}': run `just site`"


def test_page_data_has_the_history_and_the_grid():
    page = build_site.read()
    assert len(page["history"]["week_end"]) == len(page["history"]["load"]) > 500
    assert page["grid"] == {"used": len(cfg.TEAM_POINTS), "total": len(cfg.GRID)}


def test_the_explorer_covers_every_test_hour_once():
    page = build_site.read()
    hours, weeks, days = page["explorer"], page["explorer"]["weeks"], page["explorer"]["days"]
    n = page["headline"]["test_hours"]
    assert len(hours["load"]) == len(hours["forecast"]) == n
    assert weeks["first"][0] == days["first"][0] == 0
    assert all(f + h == g for f, h, g in zip(weeks["first"], weeks["hours"], weeks["first"][1:] + [n]))
    assert sorted(days["first"]) == days["first"] and len(set(days["first"])) == len(days["first"])
    for day in page["worst"]:                                  # each worst day opens its own week
        k = day["week"]
        assert weeks["first"][k] <= days["first"][days["date"].index(_iso(day["day"]))] < weeks["first"][k] + weeks["hours"][k]


def _iso(label: str) -> str:
    from datetime import datetime
    return f"{datetime.strptime(label, '%a %d %b %Y'):%Y-%m-%d}"


def test_every_number_slot_on_the_page_is_filled():
    html = (cfg.ROOT / "docs" / "index.html").read_text()
    script = html.split("const binds = {", 1)[1].split("};", 1)[0]
    slots = set(re.findall(r'data-k="(\w+)"', html))
    assert slots, "no data-k slots found"
    assert not {k for k in slots if not re.search(rf"\b{k}:", script)}
