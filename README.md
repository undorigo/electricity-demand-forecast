# Electricity demand forecast

German electricity demand: ten years of data, and an hourly forecast 24 hours ahead built on it.

Built by Team Enerlytics, a three-person capstone project at neuefische, March 2026.

[In short](#in-short) · [Why demand and not price](#why-demand-and-not-price) · [The data](#the-data) · [How it was built](#how-it-was-built) · [What held](#what-held) · [What it does not know](#what-it-does-not-know) · [Repository](#repository) · [Reproducing it](#reproducing-it)

## In short

**The question.** An energy retailer must commit tomorrow's hourly volumes today. Every megawatt-hour the forecast misses is bought or sold at the imbalance price. How close can a forecast get, using only what is knowable the day before?

**The answer.** A forecast of German grid load 24 hours ahead, hour by hour, with a test RMSE of **2,241 MWh** and **R² 0.942**. It was measured on January 2024 to January 2026, 25 months that played no part in training or tuning. That is **44 % below the naive baseline**, which repeats the same hour of the week before.

| Model | Test RMSE | Test R² | RMSE against naive |
|---|---|---|---|
| Naive baseline: same hour last week | 4,025 MWh | 0.8127 | |
| Linear regression | 5,371 MWh | 0.6662 | +33 % |
| Random forest, 50 trees of depth 5 | 3,201 MWh | 0.8815 | −21 % |
| XGBoost | 2,310 MWh | 0.9382 | −43 % |
| **LightGBM, tuned, 10-seed ensemble** | **2,241 MWh** | **0.9419** | **−44 %** |

All five share one split, one feature set and one test window, and every choice was made on the training years ([notebook 06](notebooks/03_modeling/06_compare_models_one_split.ipynb)). The models are set up as the team set them up, and the tuning effort differed: LightGBM had a 200-trial search, XGBoost an eight-point grid.

In a typical hour the forecast is off by 1,528 MWh (MAE). Germany draws about 53,000 MWh from the grid in an average hour (53,170 in 2025, in the sample data), so that is about 3 %.

The test RMSE is 1.43 times the training RMSE. The model fits the years it learned from more closely than the months it never saw, and still holds up on those.

**A correction.** The team's final notebook recorded 2,239 MWh and R² 0.942. That run let the test set decide when each model stopped adding trees, which can flatter the score. Notebook 06 measures again with the number of trees chosen on 2023, the last training year: 2,241 MWh and R² 0.942. The stopping point barely mattered: chosen on 2023, each model grows more trees (1,120 to 2,014 instead of 772 to 875) and fits the training years more closely, but scores almost the same on the test months.

## Why demand and not price

The project began aimed at day-ahead prices and moved to demand. The reasoning:

- A day-ahead price is itself a market's prediction. Forecasting it means forecasting a forecast, and the uncertainties compound.
- Grid load is a direct physical measurement. It is more stable, better understood, and it is what SMARD was built to publish.
- Price depends on drivers that are partly external and partly unknowable — fuel markets, outages, cross-border flows.

Same data, firmer ground, and a target a retailer or a TSO actually has to commit against.

## The data

Hourly, 2016 to early 2026. Only a one-year sample is committed to this repository; see [Reproducing it](#reproducing-it).

| Source | What |
|---|---|
| **SMARD** (Bundesnetzagentur) | Actual consumption (grid load), generation by type, day-ahead prices |
| **Open-Meteo Historical Weather API** | 13 weather variables on a grid of 24 points over Germany and its borders: temperature, wind speed and direction at 10 m and 100 m, shortwave, direct and diffuse radiation, cloud cover, humidity, pressure, precipitation |
| **WTI crude oil futures and the EU Weekly Oil Bulletin** | Oil and fuel prices, explored as possible demand drivers |
| German public holiday calendar | Nationwide holidays, the days before and after them, bridge days |

The weather grid is the part worth a sentence. Twenty-four points times thirteen variables is 312 hourly series, most of them telling the same story twice. They were clustered into **three weather regions** using elbow and silhouette analysis, PCA and DTW clustering: four points over the North Sea and the Baltic, the north, and the south. Each region was reduced to the mean of its points. The final model goes one step further and averages the three regions into a single value per variable.

## How it was built

Framed as supervised regression rather than a classical time-series model, because calendar effects, weather and lagged demand are easier to carry as features than as exogenous terms. Each row is an hour; the target is the grid load 24 hours later.

**Features.** Hour, weekday and month. The current load, and the load 24 and 168 hours earlier: yesterday and last week, same hour. Nine weather features averaged over the three regions: temperature, temperature squared, heating degrees below 17 °C, wind speed at 10 m and 100 m, solar radiation, cloud cover, precipitation and humidity. The merged dataset also carries holiday flags and the crude-oil price; the final model uses neither.

**Models tried.** The naive baseline, linear regression, random forest, XGBoost, FLAML's automated search over XGBoost and LightGBM, and LightGBM tuned with Optuna. LightGBM won.

**Tuning.** Optuna, 200 trials, with `TimeSeriesSplit` cross-validation over three one-year folds inside the training years: always trained on the past and validated on the future, never the other way round.

**Final model.** An ensemble of ten LightGBM models with different random seeds, averaged.

**Validation.** Trained on 2016 to 2023, tested on January 2024 to January 2026. In the clean measurement the test months are used once, to score.

## What held

- **Trees beat straight lines.** Linear regression does worse than the naive rule, 5,371 MWh against 4,025: with hour and weekday entered as plain numbers, a straight line cannot follow the daily curve. A small random forest beats the naive rule by a fifth, XGBoost and LightGBM by more than two fifths.
- **Recent demand carries the rhythm.** In the final model, the current load is the feature the trees split on most, followed by the hour of the day and the load 24 hours earlier.
- **LightGBM wins, narrowly.** XGBoost, tuned on an eight-point grid, comes within 70 MWh of the LightGBM ensemble that had a 200-trial search.
- **Crude oil did not make the final model.** It was collected and explored, and left out of the final feature set.
- **Holiday flags and new hyperparameters cut the error by a fifth, but half the recipe is lost.** The team's final presentation reported a LightGBM model with holiday flags and different hyperparameters; its run was not kept. Rebuilt from the settings on the presentation's slides ([notebook 05](notebooks/03_modeling/05_lightgbm_holiday_features.ipynb)), it reaches 1,749 MWh and R² 0.965 on the same test window, 57 % below the naive baseline. Features and hyperparameters changed together, so this does not show what the holidays alone are worth. And the search that found those hyperparameters was not kept, so nobody can check that it never looked at the test months. That is why the table above stays with the model whose every step is in this repository.

## What it does not know

Stated plainly, because they matter for anyone reading this as evidence of method.

- **It forecasts exactly 24 hours ahead, not a day-ahead schedule.** At 09:00 it forecasts 09:00 tomorrow. A real day-ahead commitment is made once, before noon, for all 24 hours of the next day, so some of those hours lie more than 24 hours ahead. The model would need adapting for that.
- **It uses the weather at the moment of forecasting, not a forecast of the target hour's weather.** A live forecast would take tomorrow's weather forecast as an input. For the training years, past weather forecasts are hard to come by: Open-Meteo, for one, archives forecasts made a day or more ahead only from January 2024 for most weather models ([Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api)). So the model learns only from what was known when the forecast was made: the observed weather of that hour. It deliberately does not use the actual weather of the target hour as a stand-in for a forecast, which would make it look better than it could ever be live. The weather values are reanalysis data from Open-Meteo's archive; live, they would have to come from a real-time source.
- **Central Germany has no weather point of its own.** The download was set up for 42 points at 1.5° spacing. Open-Meteo's free rate limit stopped 18 of them in a row, as the download's log shows: four at 49.0° N and all seven at 50.5° N and at 52.0° N. The script skipped each one after five retries. So the model's weather comes from the 24 points that arrived, and no point lies between 49.0° N and 53.5° N, which leaves out the Ruhr, Frankfurt and Berlin. What this costs in accuracy has not been measured yet.
- **Point forecasts only.** No prediction intervals, no probabilistic output. The spread across the ten ensemble members gives a rough confidence band, but it was not calibrated.
- **No retraining.** The model is static. A production version would retrain on a rolling window and monitor for drift.
- **No grid physics.** No congestion, no generation stack, no cross-border flows. This forecasts a national aggregate, nothing below it.
- **Force majeure is invisible.** Storms, outages and demand shocks are not represented.

## Repository

```
notebooks/01_data/       fetch, clean and merge the data; cluster the weather grid
notebooks/02_eda/        demand patterns, oil prices
notebooks/03_modeling/   baselines, XGBoost, FLAML, the final LightGBM ensemble, and two later checks (05, 06)
charts/                  interactive Plotly charts from the exploratory analysis
data/sample/             one year of the merged dataset, 2025
```

Notebooks 01 to 04 in `03_modeling/` are the team's record from March 2026, with their outputs as recorded. Notebook 05 reproduces the holiday model from the team's final presentation, whose run was not kept. Notebook 06 puts every model on one split and measures the final model without the test set.

## Reproducing it

**Python 3.11.**

```bash
pyenv local 3.11.3
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**The sample.** `data/sample/merged_hourly_2025.csv.gz` holds every hour of 2025 from the merged dataset, 0.96 MB. It is enough to explore the data, not to train the models, which learn from 2016 to 2023. Its columns, sources and licences are in [data/sample/README.md](data/sample/README.md).

**The full data.** Everything else is free to download, and the notebooks in `notebooks/01_data/` fetch and build it:

- **SMARD**: export consumption, generation and day-ahead prices from [smard.de](https://www.smard.de); `02_fetch_smard_generation` downloads generation
- **Weather**: `01_fetch_weather_open_meteo` pulls the 24-point grid from Open-Meteo's Historical Weather API
- Notebooks `03` to `07` clean the parts and merge them into `data/cleaned_data/merged_data_2016_2026_hourly_id_utc.csv`, the file the modeling notebooks read. The merge also expects a crude-oil price file the team downloaded by hand; it cannot be passed on, and no model uses it.

**Running the notebooks.** Running a notebook replaces its stored outputs, and those outputs are the record of the results. Work on a copy. Notebooks 05 and 06 take about 13 and 22 minutes on a 12-core laptop. Notebook 04 was run on an earlier version of the merged file that named the load column `grid_load_[mwh]`; 05 and 06 rename the current `grid_load_mwh` to match.

Data: Bundesnetzagentur | SMARD.de and Open-Meteo.com, both CC BY 4.0.
