"""Rebuild the team's model comparison (notebook 06 in the tag capstone-2026-03).

    just reproduce              # from the rebuilt dataset, all models (about 25 minutes)
    just reproduce --quick      # one LightGBM model instead of ten (about 3 minutes)

`--team-csv PATH` reads the team's own merged file instead of the rebuilt
dataset. That separates two causes of change: new library versions (same data)
and SMARD's later revisions (new data).

For the rebuilt dataset, writes the scores to reports/reproduction.csv and the test
forecasts to reports/reproduction_forecasts.parquet (`_quick` with --quick).
"""

from __future__ import annotations

import argparse
import sys
import time

import pandas as pd

from src import config as cfg
from src import data, evaluate, features, models


def team_csv_frame(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    return df.rename(columns={"grid_load_mwh": "grid_load__mwh"})


def run(frame: pd.DataFrame, quick: bool = False, log=print) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every model of the comparison on one frame in the team's layout.

    Returns the score table and the test forecasts: one row per forecast hour
    (the hour forecast, in UTC), with the actual load and each model's forecast.
    """
    s = features.team_split(features.team_features(frame))
    log(f"Train {len(s.X_train):,} rows ({s.ts_train.min():%Y-%m-%d} to {s.ts_train.max():%Y-%m-%d}), "
        f"test {len(s.X_test):,} rows ({s.ts_test.min():%Y-%m-%d} to {s.ts_test.max():%Y-%m-%d})")

    hour = s.ts_test + pd.Timedelta(hours=24) - cfg.TEAM_CLOCK_OFFSET
    forecasts = pd.DataFrame({"actual": s.y_test.to_numpy(), "naive": evaluate.naive(s.y_test).to_numpy()},
                             index=pd.DatetimeIndex(hour, name="hour_utc"))
    table = evaluate.Table(s.y_train, s.y_test)

    def add(key, name, chosen_on, tr, te):
        table.add(name, chosen_on, tr, te)
        forecasts[key] = te

    for name, (tr, te, params) in models.team_grid_models(s, log=log).items():
        add(name.lower().replace(" ", "_"), name, f"grid search in training years: {params}", tr, te)

    n_models = 1 if quick else models.N_MODELS
    t0 = time.time()
    tr, te, trees = models.lightgbm_ensemble(s, "validation", n_models=n_models, log=log)
    add("lightgbm", f"LightGBM, {n_models} model{'s' if n_models > 1 else ''}, trees chosen on 2023",
        f"2023 (last training year): {trees}", tr, te)
    if not quick:
        tr, te, trees = models.lightgbm_ensemble(s, "test", log=log)
        add("lightgbm_notebook_04", f"LightGBM, {models.N_MODELS} models, as in notebook 04",
            f"test set (early stopping): {trees}", tr, te)
    log(f"LightGBM: {(time.time() - t0) / 60:.1f} min")
    return table.frame(), forecasts


def main(argv=None) -> pd.DataFrame:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="one LightGBM model, clean version only")
    ap.add_argument("--team-csv", help="read the team's merged CSV instead of the rebuilt dataset")
    args = ap.parse_args(argv)

    frame = team_csv_frame(args.team_csv) if args.team_csv else data.team_frame(data.read())
    out, forecasts = run(frame, quick=args.quick)
    out.insert(0, "data", "team CSV" if args.team_csv else "rebuilt")
    if not args.team_csv:
        cfg.REPORTS.mkdir(exist_ok=True)
        stem = "reproduction_quick" if args.quick else "reproduction"
        paths = [cfg.REPORTS / f"{stem}.csv", cfg.REPORTS / f"{stem}_forecasts.parquet"]
        out.to_csv(paths[0], index=False, float_format="%.4f")
        forecasts.to_parquet(paths[1])
        print("Wrote", ", ".join(str(p.relative_to(cfg.ROOT)) for p in paths))
    pd.set_option("display.width", 220)
    print(out.drop(columns=["chosen_on"]).round(4).to_string(index=False))
    return out


if __name__ == "__main__":
    main(sys.argv[1:])
