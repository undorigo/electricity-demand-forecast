"""The project page's data: docs/data.js, from reports/ and the dataset.

The page (docs/index.html) takes every number and chart from this one file, so
updating the page means running `just site` and committing docs/data.js.
A test checks that the file still agrees with reports/.

The weekly demand history needs data/modeling_dataset.csv. Without it, the
history already in docs/data.js is kept.
"""

from __future__ import annotations

import json
import subprocess
from datetime import date

import holidays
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

    # A typical week: the full test week whose average miss is the median (as in notebook 4)
    weeks = local["miss"].resample("W-SUN").agg(["mean", "size"])
    weeks = weeks[weeks["size"] == 168]
    end = weeks["mean"].sub(weeks["mean"].median()).abs().idxmin()
    week = local[end - pd.Timedelta(days=6): end + pd.Timedelta(hours=23)]
    typical = {
        "span": f"{week.index.min():%d %b} to {week.index.max():%d %b %Y}",
        "hours": [f"{t:%a %d %b, %H:%M}" for t in week.index],
        "days": [[i, f"{t:%a %d}"] for i, t in enumerate(week.index) if t.hour == 0],
        "actual": week["actual"].round().astype(int).tolist(),
        "forecast": week["lightgbm"].round().astype(int).tolist(),
        "naive": week["naive"].round().astype(int).tolist(),
        "mae": round(week["miss"].mean()),
    }

    by_kind = fc.groupby("kind")[["miss", "naive_miss"]].mean()
    counts = fc["kind"].value_counts()
    kinds = [{"kind": k, "label": KINDS[k], "hours": int(counts[k]), "mae": round(by_kind.loc[k, "miss"]),
              "naive_mae": round(by_kind.loc[k, "naive_miss"])} for k in KINDS]
    hardest = max(kinds, key=lambda k: k["mae"])

    names = holidays.Germany(years=range(local.index.min().year, local.index.max().year + 1),
                             language="en_US")
    days = local.resample("D").agg({"miss": "mean", "actual": "mean", "lightgbm": "mean"})
    worst = [{"day": f"{d:%a %d %b %Y}", "holiday": names.get(d.date(), ""), "miss": round(row.miss),
              "actual": round(row.actual), "forecast": round(row.lightgbm)}
             for d, row in days.nlargest(10, "miss").iterrows()]

    return {
        "headline": headline,
        "models": models,
        "models_title": f"{SHOWN[best][1]} misses least",
        "week": typical,
        "kinds": kinds,
        "kinds_title": f"{hardest['label']} are the hardest days",
        "worst": worst,
    }


def history(df: pd.DataFrame) -> dict:
    """Weekly average grid load, whole weeks only (as in notebook 1)."""
    weeks = df["load_mwh"].tz_convert(cfg.TZ).resample("W").agg(["mean", "size"])
    weekly = weeks.loc[weeks["size"] >= 167, "mean"]          # 167 or 169 hours when clocks change
    return {"week_end": [f"{d:%Y-%m-%d}" for d in weekly.index],
            "load": weekly.round().astype(int).tolist()}


def read(path=cfg.SITE_DATA) -> dict:
    """docs/data.js back as a dict."""
    text = path.read_text().split("window.SITE = ", 1)[1].strip()
    return json.loads(text.removesuffix(";"))


def write(site: dict, path=cfg.SITE_DATA) -> None:
    """One top-level key per line, so a change shows up as a readable diff."""
    lines = [f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False, separators=(',', ':'))}"
             for k, v in site.items()]
    path.write_text("// Written by `just site` (scripts/build_site.py). Do not edit by hand.\n"
                    "window.SITE = {\n" + ",\n".join(lines) + "\n};\n")


def _reports_commit() -> str | None:
    out = subprocess.run(["git", "log", "-1", "--format=%h", "--", "reports/"], cwd=cfg.ROOT,
                         capture_output=True, text=True)
    return out.stdout.strip() or None


def main() -> None:
    site = from_reports()
    if cfg.DATASET.exists():
        site["history"] = history(data.read(cfg.DATASET))
    elif cfg.SITE_DATA.exists():
        site["history"] = read()["history"]
        print("No data/modeling_dataset.csv: kept the demand history already in docs/data.js")
    else:
        raise SystemExit("The demand history needs data/modeling_dataset.csv: run `just pull` and `just dataset`")
    site["grid"] = {"used": len(cfg.TEAM_POINTS), "total": len(cfg.GRID)}
    site["made"] = {"date": f"{date.today():%Y-%m-%d}", "reports_commit": _reports_commit()}
    write(site)
    h = site["headline"]
    print(f"Wrote {cfg.SITE_DATA.relative_to(cfg.ROOT)} ({cfg.SITE_DATA.stat().st_size / 1e3:.0f} kB): "
          f"{h['model']} RMSE {h['rmse']:,} MWh, {h['vs_naive']:+.0%} against the naive rule")


if __name__ == "__main__":
    main()
