"""The project page's data: docs/data.js and docs/hours.js, from reports/ and the dataset.

The page (docs/index.html) takes every number and chart from these two files, so
updating the page means running `just site` and committing them. data.js holds
the results; hours.js every hour of the test, for the page's week explorer.
A test checks that both still agree with reports/.

The weekly demand history needs data/modeling_dataset.csv. Without it, the
history already in docs/data.js is kept.
"""

from __future__ import annotations

import json
import subprocess
from datetime import date

import holidays
import numpy as np
import pandas as pd

from src import config as cfg
from src import data, features

RESULT = "LightGBM, 10 models, trees chosen on 2023"      # the headline model
NAIVE = "Naive: same hour last week"
SHOWN = {                                                  # report name -> (label, short name)
    NAIVE: ("Same hour last week", "The naive rule"),
    "Linear regression": ("Linear regression", "Linear regression"),
    "Random forest": ("Random forest", "Random forest"),
    "XGBoost": ("XGBoost", "XGBoost"),
    RESULT: ("LightGBM, 10-model ensemble", "LightGBM"),
}
KINDS = {"workday": "Workdays", "Saturday": "Saturdays", "Sunday": "Sundays", "holiday": "Holidays"}
HOURS = cfg.SITE_DATA.with_name("hours.js")               # the hourly series, kept apart from data.js
HOURLY = "explorer"                                       # the key written to hours.js
WEEK = 168                                                # hours; the naive rule looks back this far


def from_reports(reports=cfg.REPORTS) -> dict:
    """Everything the page shows about the models, read from reports/ only."""
    table = pd.read_csv(reports / "reproduction.csv").set_index("model")
    fc = pd.read_parquet(reports / "reproduction_forecasts.parquet")
    fc["miss"] = (fc["lightgbm"] - fc["actual"]).abs()
    fc["naive_miss"] = (fc["naive"] - fc["actual"]).abs()
    fc["kind"] = features.day_types(fc.index)
    local = fc.tz_convert(cfg.TZ)
    made = local.index - pd.Timedelta(hours=24)              # when each forecast was made
    r = table.loc[RESULT]

    headline = {
        "model": SHOWN[RESULT][1], "rmse": round(r.rmse), "mae": round(r.mae),
        "r2": round(r.r2, 3), "vs_naive": round(r.vs_naive, 3),
        "naive_rmse": round(table.loc[NAIVE].rmse), "test_hours": int(r.test_rows),
        "mean_load": round(fc["actual"].mean()), "mae_share": round(r.mae / fc["actual"].mean(), 3),
        "test_from": f"{made.min():%Y-%m-%d}", "test_to": f"{made.max():%Y-%m-%d}",
        "test_span": f"{made.min():%B %Y} to {made.max():%B %Y}",
    }

    models = [{"label": SHOWN[m][0], "rmse": round(table.loc[m].rmse), "mae": round(table.loc[m].mae),
               "r2": round(table.loc[m].r2, 3),
               "vs_naive": None if m == NAIVE else round(table.loc[m].vs_naive, 3),
               "result": m == RESULT, "naive": m == NAIVE} for m in SHOWN]
    best = min((m for m in SHOWN if m != NAIVE), key=lambda m: table.loc[m].rmse)

    # Weeks run Monday to Sunday, local time; the first and last may be partial.
    # The typical week is the whole week whose average miss is the median (as in notebook 4).
    # The naive rule's score is left out for a week it cannot forecast in full (its first 168 hours).
    pos = pd.Series(np.arange(len(local)), index=local.index)
    naive_whole = local["naive_miss"].isna().resample("W-SUN").sum() == 0
    weeks = pd.DataFrame({"first": pos.resample("W-SUN").min(), "hours": pos.resample("W-SUN").size(),
                          "mae": local["miss"].resample("W-SUN").mean(),
                          "naive_mae": local["naive_miss"].resample("W-SUN").mean().where(naive_whole)})
    weeks["span"] = [_span(local.index[f:f + n]) for f, n in zip(weeks["first"], weeks["hours"])]
    whole = weeks[weeks["hours"] == WEEK]
    at = {end: k for k, end in enumerate(weeks.index)}
    typical = whole["mae"].sub(whole["mae"].median()).abs().idxmin()
    week = {
        "typical": at[typical], "worst": at[whole["mae"].idxmax()], "best": at[whole["mae"].idxmin()],
        "span": weeks.loc[typical, "span"], "mae": round(weeks.loc[typical, "mae"]),
    }

    by_kind = fc.groupby("kind")[["miss", "naive_miss"]].mean()
    counts = fc["kind"].value_counts()
    kinds = [{"kind": k, "label": KINDS[k], "hours": int(counts[k]), "mae": round(by_kind.loc[k, "miss"]),
              "naive_mae": round(by_kind.loc[k, "naive_miss"])} for k in KINDS]
    hardest = max(kinds, key=lambda k: k["mae"])

    names = holidays.Germany(years=range(local.index.min().year, local.index.max().year + 1),
                             language="en_US")
    days = local.resample("D").agg({"miss": "mean", "naive_miss": "mean", "actual": "mean", "lightgbm": "mean"})
    days["first"] = pos.resample("D").min()
    days["week"] = np.searchsorted(weeks["first"].to_numpy(), days["first"].to_numpy(), side="right") - 1
    worst = [{"day": f"{d:%a %d %b %Y}", "holiday": names.get(d.date(), ""), "miss": round(row.miss),
              "actual": round(row.actual), "forecast": round(row.lightgbm), "week": int(row.week)}
             for d, row in days.nlargest(10, "miss").iterrows()]

    # Every hour of the test, for the week explorer. The naive rule's forecast is the
    # load one week earlier, so the page derives it from the load (none in the first week).
    if not np.array_equal(fc["naive"].to_numpy()[WEEK:], fc["actual"].to_numpy()[:-WEEK]):
        raise ValueError("The naive forecasts are not the load one week earlier")
    explorer = {
        "start": f"{fc.index[0]:%Y-%m-%dT%H:%MZ}",           # the first hour forecast, UTC
        "load": _ints(fc["actual"]), "forecast": _ints(fc["lightgbm"]),
        "days": {"date": [f"{d:%Y-%m-%d}" for d in days.index], "first": _ints(days["first"]),
                 "miss": _ints(days["miss"]), "naive_miss": _ints(days["naive_miss"])},
        "weeks": {"first": _ints(weeks["first"]), "hours": _ints(weeks["hours"]), "span": weeks["span"].tolist(),
                  "mae": _ints(weeks["mae"]), "naive_mae": _ints(weeks["naive_mae"])},
        "holidays": {f"{d:%Y-%m-%d}": names[d.date()] for d in days.index if d.date() in names},
    }

    return {
        "headline": headline,
        "models": models,
        "models_title": f"{SHOWN[best][1]} has the lowest RMSE",
        "week": week,
        "kinds": kinds,
        "kinds_title": f"{hardest['label']} are the hardest days",
        "worst": worst,
        HOURLY: explorer,
    }


def _ints(values: pd.Series) -> list:
    """Whole numbers for the page; null where there is no value."""
    return [None if pd.isna(v) else round(v) for v in values]


def _span(hours: pd.DatetimeIndex) -> str:
    """'10 Jun to 16 Jun 2024' for the days these hours cover."""
    return f"{hours.min():%d %b} to {hours.max():%d %b %Y}"


def history(df: pd.DataFrame) -> dict:
    """Weekly average grid load, whole weeks only (as in notebook 1)."""
    weeks = df["load_mwh"].tz_convert(cfg.TZ).resample("W").agg(["mean", "size"])
    weekly = weeks.loc[weeks["size"] >= 167, "mean"]          # 167 or 169 hours when clocks change
    return {"week_end": [f"{d:%Y-%m-%d}" for d in weekly.index],
            "load": weekly.round().astype(int).tolist()}


def read(path=cfg.SITE_DATA, hours=HOURS) -> dict:
    """docs/data.js and docs/hours.js back as one dict."""
    site = _load(path, "window.SITE = ")
    site[HOURLY] = _load(hours, "window.HOURS = ")
    return site


def _load(path, prefix: str) -> dict:
    return json.loads(path.read_text().split(prefix, 1)[1].strip().removesuffix(";"))


def write(site: dict, path=cfg.SITE_DATA, hours=HOURS) -> None:
    """One top-level key per line, so a change shows up as a readable diff."""
    site = dict(site)
    _dump(hours, "HOURS", site.pop(HOURLY))
    _dump(path, "SITE", site)


def _dump(path, name: str, values: dict) -> None:
    lines = [f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False, separators=(',', ':'))}"
             for k, v in values.items()]
    path.write_text("// Written by `just site` (scripts/build_site.py). Do not edit by hand.\n"
                    f"window.{name} = {{\n" + ",\n".join(lines) + "\n};\n")


def _reports_commit() -> str | None:
    out = subprocess.run(["git", "log", "-1", "--format=%h", "--", "reports/"], cwd=cfg.ROOT,
                         capture_output=True, text=True)
    return out.stdout.strip() or None


def main() -> None:
    site = from_reports()
    if cfg.DATASET.exists():
        site["history"] = history(data.read(cfg.DATASET))
    elif cfg.SITE_DATA.exists():
        site["history"] = _load(cfg.SITE_DATA, "window.SITE = ")["history"]
        print("No data/modeling_dataset.csv: kept the demand history already in docs/data.js")
    else:
        raise SystemExit("The demand history needs data/modeling_dataset.csv: run `just pull` and `just dataset`")
    site["grid"] = {"used": len(cfg.TEAM_POINTS), "total": len(cfg.GRID)}
    site["made"] = {"date": f"{date.today():%Y-%m-%d}", "reports_commit": _reports_commit()}
    write(site)
    h = site["headline"]
    sizes = ", ".join(f"{f.relative_to(cfg.ROOT)} ({f.stat().st_size / 1e3:.0f} kB)" for f in (cfg.SITE_DATA, HOURS))
    print(f"Wrote {sizes}: {h['model']} RMSE {h['rmse']:,} MWh, {h['vs_naive']:+.0%} against the naive rule")


if __name__ == "__main__":
    main()
