# Electricity demand forecast

Germany's hourly electricity demand, forecast 24 hours ahead from public data.

Built by Team Enerlytics, a three-person capstone project at neuefische, March 2026. Rebuilt since December 2026 as a reproducible, tested code base; see [Where it is heading](#where-it-is-heading).

**Project page with interactive charts: [undorigo.github.io/electricity-demand-forecast](https://undorigo.github.io/electricity-demand-forecast/)**

[In short](#in-short) · [How it works](#how-it-works) · [What it does not know](#what-it-does-not-know) · [Where it is heading](#where-it-is-heading) · [Repository](#repository) · [Reproducing it](#reproducing-it)

## In short

**The question.** Suppliers and grid operators commit tomorrow's electricity today. Every megawatt-hour a forecast misses has to be bought or sold at short notice. How close can a forecast get with public data only?

**The answer.** A LightGBM ensemble has an RMSE of **2,284 MWh**, **43 % lower** than the naive rule "same hour last week" (4,031 MWh). RMSE is the measure the models are compared on: lower is better, and large misses weigh more than small ones. The test covered 18,288 hours, January 2024 to January 2026, that played no part in training or in choosing any setting.

| Model | Test RMSE | R² | RMSE against the naive rule |
|---|---|---|---|
| Naive rule: same hour last week | 4,031 MWh | 0.812 |  |
| Linear regression | 5,368 MWh | 0.666 | +33 % |
| Random forest, 50 trees of depth 5 | 3,205 MWh | 0.881 | −21 % |
| XGBoost | 2,337 MWh | 0.937 | −42 % |
| **LightGBM, tuned, 10-model ensemble** | **2,284 MWh** | **0.940** | **−43 %** |

All models share one split, one set of inputs and one test window ([notebook 3](notebooks/03_model_comparison.ipynb)). They are set up as the team set them up; LightGBM had a 200-trial tuning search, XGBoost an eight-point grid, so the comparison is not yet even.

The average miss (MAE) is 1,566 MWh: in an average hour the forecast is off by that much, too high or too low. That is about 3 % of the 53,474 MWh Germany drew from the grid in an average test hour.

**Rebuilt from fresh data.** The team's notebook 06 measured 2,241 MWh on its March 2026 download. Run on that same file, the code in `src/` matches it to within 2 MWh, and a test checks this. The figures above come from a December 2026 download, after SMARD revised some load data ([notebook 1](notebooks/01_dataset.ipynb)).

**Why demand and not price.** The project began with day-ahead prices. A price is itself a market's forecast and depends on fuel markets, outages and trade; grid load is a physical measurement with steadier drivers.

## How it works

**Data.** One file, `data/modeling_dataset.csv`: every hour from 2016 to November 2026 with Germany's grid load from [SMARD](https://www.smard.de) (Bundesnetzagentur) and seven weather variables from [Open-Meteo](https://open-meteo.com), averaged over three regions. [Notebook 1](notebooks/01_dataset.ipynb) shows where each column comes from.

**Inputs.** At hour *t* the model forecasts the load at *t* + 24 h from what is known at *t*: hour, weekday and month; the current load and the load 24 and 168 hours before; temperature (plain, squared, and degrees below 17 °C), wind at 10 m and 100 m, solar radiation, cloud cover, precipitation and humidity. A test checks that no input reads the future.

**Models.** The naive rule, linear regression, random forest, XGBoost, and an ensemble of ten LightGBM models with different random seeds, averaged.

**Validation.** Trained on 2016 to 2023, tested once on January 2024 to January 2026. Every setting, including when each LightGBM model stops adding trees, is chosen on the training years.

**The team's final model let the test years choose its size.** Each of its ten LightGBM models kept adding trees until its error on the test years stopped falling ([the team's notebook 04](https://github.com/undorigo/electricity-demand-forecast/blob/capstone-2026-03/notebooks/03_modeling/04_lightgbm_optuna_ensemble.ipynb)). So the test helped shape the model it was meant to judge. The code here chooses that number on 2023, the last training year, instead. The gap is small: 2,241 against the team's 2,239 MWh on the team's data, and 2,284 against 2,280 MWh on the new download. Only the first of each pair counts as a test result.

## What it does not know

- **One hour at a time, not tomorrow's schedule.** At 09:00 it forecasts 09:00 tomorrow. A real day-ahead plan is made once, before the 12:00 auction, for all 24 hours of the next day, 13 to 36 hours ahead. The single 24-hour horizon is enough to learn what drives demand; the full schedule is stage 3.
- **Observed weather, not weather forecasts.** Live, only forecasts exist. Open-Meteo archives past forecasts only from 2024 for most weather models, too late for the training years ([Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api)). The model uses the weather observed at the moment of forecasting, never the target hour's actual weather.
- **No holidays.** The model treats a holiday like any other weekday and misses most on those days ([notebook 4](notebooks/04_forecast_errors.ipynb)).
- **Central Germany has no weather point.** Open-Meteo's free rate limit made the team's download skip 18 of its 42 grid points, and none of the 24 left lies between 49.0° N and 53.5° N.
- **Single numbers, no ranges.** It does not say how sure it is.
- **No live operation.** No schedule, monitoring or retraining; [docs/next-steps.md](docs/next-steps.md) lists what that would take.

## Where it is heading

1. **A reproducible code base** (done): data from the public sources with two commands, the team's models in `src/`, tests, and notebooks built on the code.
2. **A better model**, each change measured on its own: holiday flags, an equal tuning budget for LightGBM and XGBoost, weather from all 42 grid points, and forecast ranges scored by how often they hold.
3. **Closer to real use:** the full next-day schedule before the auction, archived weather forecasts from 2024, and the grid operators' own forecast as a benchmark.

## Repository

```
src/            data download, dataset, features, models, evaluation
scripts/        the commands behind `just`
tests/          offline tests; `just test-slow` reruns the model comparison
notebooks/      1 dataset · 2 demand patterns · 3 model comparison · 4 forecast errors
reports/        the comparison's scores and test forecasts, written by `just reproduce`
data/sample/    one year of the dataset, 2025
docs/           the project page (index.html; its numbers in data.js and hours.js, from `just site`) and next steps toward daily use
```

The team's original notebooks are kept, with their outputs, in the git tag [`capstone-2026-03`](https://github.com/undorigo/electricity-demand-forecast/tree/capstone-2026-03).

## Reproducing it

You need Python 3.11 and [just](https://just.systems).

```bash
just setup       # .venv with the pinned libraries
just test        # offline tests, a few seconds
just notebooks   # run the notebooks
```

Notebooks 1 and 2 run on the sample in `data/sample/` ([its README](data/sample/README.md)). Notebooks 3 and 4 read `reports/`. To rebuild everything from the sources:

```bash
just pull        # download to data/raw/: about 1.6 hours, mostly waiting for Open-Meteo's rate limit
just dataset     # data/modeling_dataset.csv, under a minute
just reproduce   # the model comparison, about 25 minutes
just site        # the project page's numbers, from reports/: seconds
```

SMARD revises its data now and then, so a later download can give slightly different figures.

Data: Bundesnetzagentur | SMARD.de and Open-Meteo.com, both CC BY 4.0.
