"""The team's models, with the settings it chose.

`team_grid_models` repeats notebook 06's grid searches (3 time-ordered folds
inside the training years). `lightgbm_ensemble` is the committed final model:
10 LightGBM models with the hyperparameters of the team's 200-trial Optuna
search, differing only in their seed, averaged.
"""

from __future__ import annotations

import time

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from src.features import Split

SEED = 42
N_MODELS = 10
VALID_FROM = pd.Timestamp("2023-01-01", tz="UTC")   # the last training year chooses the trees

# Best hyperparameters of the team's Optuna search, as notebook 04 printed them
LGB_PARAMS = {
    "boosting_type": "gbdt",
    "learning_rate": 0.006328970133699909,
    "max_depth": 10,
    "num_leaves": 551,
    "min_child_samples": 89,
    "subsample": 0.5440399034798375,
    "colsample_bytree": 0.9327746385763334,
    "reg_alpha": 0.00032970102829343786,
    "reg_lambda": 1.1353702690827528e-06,
    "min_split_gain": 1.7909475362309906,
    "objective": "regression",
    "metric": "rmse",
    "n_estimators": 3000,
    "n_jobs": -1,
    "verbosity": -1,
}


def _stop():
    return [lgb.early_stopping(50, verbose=False), lgb.log_evaluation(period=-1)]


def team_grid_models(s: Split, log=print) -> dict[str, tuple]:
    """Linear regression, random forest and XGBoost, each chosen by grid search on the training years."""
    folds = TimeSeriesSplit(n_splits=3, test_size=365 * 24, gap=24)
    setups = {
        "Linear regression": (Pipeline([("scaler", StandardScaler()), ("model", LinearRegression())]), {}),
        "Random forest": (Pipeline([("model", RandomForestRegressor(random_state=SEED))]),
                          {"model__n_estimators": [50], "model__max_depth": [5]}),
        "XGBoost": (Pipeline([("model", XGBRegressor(random_state=SEED))]),
                    {"model__n_estimators": [100, 200], "model__learning_rate": [0.05, 0.1],
                     "model__max_depth": [3, 6]}),
    }
    out = {}
    for name, (pipe, grid) in setups.items():
        t0 = time.time()
        search = GridSearchCV(pipe, grid, cv=folds, scoring="neg_mean_absolute_error", n_jobs=1)
        search.fit(s.X_train, s.y_train)
        best = search.best_estimator_
        out[name] = (best.predict(s.X_train), best.predict(s.X_test), search.best_params_)
        log(f"{name}: {search.best_params_} ({time.time() - t0:.0f} s)")
    return out


def lightgbm_ensemble(s: Split, trees_from: str = "validation", n_models: int = N_MODELS,
                      log=print):
    """The team's 10-model LightGBM ensemble. Returns (train_pred, test_pred, trees per model).

    `n_models=1` gives a quick check with the first seed only.

    trees_from="validation": each model's number of trees is chosen on 2023, the last
    training year, then the model is refitted on all training years. Nothing about the
    test years is used. This is the clean version.
    trees_from="test": as in notebook 04, early stopping watches the test set itself.
    Kept only to show that the port matches the team's number.
    """
    t0 = time.time()
    train_preds, test_preds, trees = [], [], []
    inner = (s.ts_train < VALID_FROM).to_numpy()
    for i in range(n_models):
        seed = SEED + i * 100
        if trees_from == "test":
            model = lgb.LGBMRegressor(**{**LGB_PARAMS, "random_state": seed})
            model.fit(s.X_train, s.y_train, eval_X=s.X_test, eval_y=s.y_test, callbacks=_stop())
            n = model.best_iteration_
        else:
            probe = lgb.LGBMRegressor(**{**LGB_PARAMS, "random_state": seed})
            probe.fit(s.X_train[inner], s.y_train[inner],
                      eval_X=s.X_train[~inner], eval_y=s.y_train[~inner], callbacks=_stop())
            n = probe.best_iteration_
            model = lgb.LGBMRegressor(**{**LGB_PARAMS, "n_estimators": n, "random_state": seed})
            model.fit(s.X_train, s.y_train)
        trees.append(n)
        train_preds.append(model.predict(s.X_train))
        test_preds.append(model.predict(s.X_test))
        log(f"  model {i + 1}/{n_models}: {n} trees, {(time.time() - t0) / 60:.1f} min")
    return np.mean(train_preds, axis=0), np.mean(test_preds, axis=0), trees
