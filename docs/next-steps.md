# From a study to daily use: next steps

This project shows that a model can forecast German electricity demand well
from public data. It is not built for daily use. This page lists what daily
use would take, in the order we would do it, with tools that fit each step.
None of it is built here.

## 1. Forecast the whole next day, before the auction

**Why.** Grid operators and suppliers need all 24 hours of tomorrow before the
day-ahead auction closes at 12:00. The model here forecasts one hour, 24 hours
ahead, every hour, so tomorrow afternoon's forecast would come too late.

**What.** Issue one forecast a day, before noon, for every hour of the next
day: 13 to 36 hours ahead, from data published by then.

## 2. Use weather forecasts, not observed weather

**Why.** The model learns from observed weather. Live, only forecasts exist,
and they are less accurate the further ahead they look.

**What.** Feed tomorrow's weather forecast into the model, and test it with
forecasts as they were made at the time.

**Tools.** Open-Meteo's [Forecast API](https://open-meteo.com/en/docs) for live
forecasts; its [Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api)
for archived forecasts (from January 2024 for most weather models).

## 3. A data flow that runs by itself

**Why.** A forecast is only as good as its latest inputs, and sources are
late, revised or down at times. SMARD revised years of load data between this
project's two downloads (see the data notebook).

**What.** Download on a schedule, check each delivery (complete hours, values
in a plausible range, no unexpected revisions), and store what arrived.

**Tools.** Scheduling: GitHub Actions (cron) for a small setup; Prefect,
Dagster or Apache Airflow as it grows. Checks: pandera or Great Expectations.
Versioned data: DVC, or dated folders in object storage.

## 4. Keep track of models and runs

**Why.** To know which model made which forecast, and to compare a new model
with the one in use.

**Tools.** MLflow: tracking for every run's settings and scores, and its Model
Registry to mark the model in use (for example with a `champion` alias).

## 5. Watch the forecasts

**Why.** Demand changes: heat pumps, electric cars, rooftop solar, economic
shocks. A model trained on the past slowly gets worse.

**What.** Each day, compare yesterday's forecast with the actual demand, and
check whether today's inputs still look like the training data (drift).
Alert someone when either moves past a threshold.

**Tools.** Evidently for drift and accuracy reports; alerts by e-mail or Slack
from the scheduler. At larger scale: Prometheus and Grafana.

## 6. Retrain

**Why.** To keep up with the changes the monitoring finds.

**What.** Retrain on a schedule (monthly, say) or when an alert fires. Test
the new model on recent weeks it has not seen (a backtest) and replace the
model in use only if it does better.

**Tools.** The scheduler from step 3 runs the job: a GitHub Actions workflow,
a Prefect deployment or an Airflow DAG. Optuna re-tunes the settings when
needed. MLflow's registry holds the old and new model side by side, so going
back takes one step.

## 7. A fallback

**Why.** A missing input should not mean a missing forecast.

**What.** If data is late or the model fails, publish a simpler forecast and
say so: the naive rule (same hour last week) or the grid operators' own
forecast published on SMARD.

## 8. Ranges, not single numbers

**Why.** A planner needs to know how sure the forecast is: a quiet Tuesday is
easier than a holiday or a cold snap.

**What.** Forecast a range (for example, the band demand should fall in 8
times out of 10) and check that it does.

**Tools.** LightGBM's quantile objective or XGBoost's `reg:quantileerror`;
conformal prediction (for example with MAPIE).

## 9. Explain the forecast

**Why.** People act on a forecast they understand.

**Tools.** SHAP values show which inputs pushed a forecast up or down.

## 10. Deliver it

**What.** A daily file or a small web service, plus a page that shows the
forecast, its range and how recent forecasts did.

**Tools.** A file published by the scheduled job (for example to GitHub
Pages), or an API with FastAPI, packaged with Docker.
