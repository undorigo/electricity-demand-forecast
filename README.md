# Electricity demand forecast

German electricity demand: ten years of data, and an hourly day-ahead forecast built on it.

Built by **Artem Gomberg**, **Ivo Valentin Kafemann** and **Nate Wenzel** as a capstone project at neuefische, March 2026.

[In short](#in-short) · [Why demand and not price](#why-demand-and-not-price) · [The data](#the-data) · [How it was built](#how-it-was-built) · [What held](#what-held) · [What it does not know](#what-it-does-not-know) · [Repository](#repository) · [Reproducing it](#reproducing-it)

## In short

**The question.** An energy retailer must commit tomorrow's hourly volumes today. Every megawatt-hour the forecast misses is bought or sold at the imbalance price. How close can a forecast get, using only what is knowable the day before?

**The answer.** An hourly day-ahead forecast of German grid load with a test RMSE of **2,239 MWh** and **R² 0.942**, measured on two full years held back until the end. That is **44 % below the naive baseline**, which carries an RMSE of 4,007 MWh over the same period.

| Model | Test RMSE | Test R² |
|---|---|---|
| Naive baseline (previous day, same hour) | 4,007 MWh | 0.818 |
| Linear regression | 6,223 MWh | 0.554 |
| LightGBM, tuned, 10-seed ensemble | **2,239 MWh** | **0.942** |

Germany consumes roughly 53,000 MWh in an average hour, so the model is typically off by about 4 % of the mean. At an imbalance price of €50/MWh, that is on the order of €110,000 of average hourly exposure against roughly €200,000 for the naive rule — an illustration of scale, not a settled business case.

The training-to-test RMSE ratio is 1.31. The model generalises to two years it has never seen, with mild overfitting that the ensemble smooths rather than removes.

## Why demand and not price

The project began aimed at day-ahead prices and moved to demand. The reasoning:

- A day-ahead price is itself a market's prediction. Forecasting it means forecasting a forecast, and the uncertainties compound.
- Grid load is a direct physical measurement. It is more stable, better understood, and it is what SMARD was built to publish.
- Price depends on drivers that are partly external and partly unknowable — fuel markets, outages, cross-border flows.

Same data, firmer ground, and a target a retailer or a TSO actually has to commit against.

## The data

Hourly, 2016 to 2026. None of it is committed to this repository; see [Reproducing it](#reproducing-it).

| Source | What |
|---|---|
| **SMARD** (Bundesnetzagentur) | Actual consumption (grid load), generation by type, day-ahead prices |
| **Open-Meteo archive API** | 13 weather variables on a 24-point grid over Germany: temperature, wind speed at 10 m and 100 m, shortwave, direct and diffuse radiation, cloud cover, humidity, pressure, precipitation |
| **WTI futures and the EU Weekly Oil Bulletin** | Crude oil prices, tested as a demand driver |
| German public holiday calendar | Holidays, bridge days, the day before a holiday |

The weather grid is the part worth a sentence. Twenty-four points times thirteen variables is 312 hourly series, most of them telling the same story twice. They were clustered into **three weather regions** — north coast, central, south — using elbow and silhouette analysis, PCA and DTW clustering, then reduced to cluster means and standard deviations. That turned a wide, collinear block into a handful of features the model could use.

## How it was built

Framed as supervised regression rather than a classical time-series model, because calendar effects, holidays, weather and lagged demand are easier to carry as features than as exogenous terms.

**Features.** Hour, weekday, month, season. Demand 24 hours and 168 hours ago — yesterday and last week, same hour. Holidays, bridge days, pre-holidays. Weather cluster means. Crude oil.

**Models tried.** Linear regression as a floor, then XGBoost, CatBoost, SARIMA and SARIMAX, and Amazon's Chronos time-series foundation model as an outside benchmark. LightGBM won.

**Tuning.** Optuna, 200 trials, with `TimeSeriesSplit` cross-validation — always trained on the past and validated on the future, never the other way round.

**Final model.** An ensemble of ten LightGBM models with different random seeds, averaged.

**Validation.** Two full years, 2024 and 2025, held back from the start and scored once at the end. No leakage, no tuning against the test set.

## What held

- **Holidays were the feature that changed everything.** German public holidays and the days around them break the weekly rhythm, and modelling them explicitly moved the error more than any amount of tuning.
- **Lagged demand carries the rhythm.** Yesterday at this hour and last week at this hour are the two strongest single predictors.
- **Weather helps, but less than expected** once lagged demand is in the model — lagged demand already contains yesterday's weather.
- **Crude oil did not earn its place.** It was collected, tested and left out of the final feature set.
- **The hard week is Christmas.** Demand abandons the weekly pattern entirely between 24 and 26 December, and the model reads the days as Sundays that are not Sundays. The holiday features narrow the gap without closing it.

## What it does not know

Stated plainly, because they matter for anyone reading this as evidence of method.

- **The model uses observed weather, not forecast weather.** In production, a day-ahead forecast can only use a weather forecast, which carries its own error. The numbers here are therefore an upper bound on what the same features would achieve operationally.
- **Point forecasts only.** No prediction intervals, no probabilistic output. The spread across the ten ensemble members gives a rough confidence band, but it was not calibrated.
- **No retraining.** The model is static. A production version would retrain on a rolling window and monitor for drift.
- **No grid physics.** No congestion, no generation stack, no cross-border flows. This forecasts a national aggregate, nothing below it.
- **Force majeure is invisible.** Storms, outages and demand shocks are not represented, and they are where the remaining error lives.

## Repository

```
notebooks/01_EDA/        data merging, exploratory analysis, weather scraping and clustering
notebooks/02_modeling/   baseline, model comparison, Optuna tuning, final ensemble
charts/                  interactive Plotly charts from the exploratory analysis
```

## Reproducing it

The data is not in this repository. It is large, it changes, and all of it is free to download. The notebooks in `notebooks/01_EDA/` fetch it:

- **SMARD**: export from [smard.de](https://www.smard.de), or use the scraping notebook
- **Weather**: `01_Webscrapping_Weather_Data.ipynb` pulls the 24-point grid from the Open-Meteo archive API

```bash
pyenv local 3.11.3
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Then run the notebooks in order: `01_EDA/` to build the merged dataset, `02_modeling/` to train and score.
