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


def test_every_number_slot_on_the_page_is_filled():
    html = (cfg.ROOT / "docs" / "index.html").read_text()
    script = html.split("const binds = {", 1)[1].split("};", 1)[0]
    slots = set(re.findall(r'data-k="(\w+)"', html))
    assert slots, "no data-k slots found"
    assert not {k for k in slots if not re.search(rf"\b{k}:", script)}
