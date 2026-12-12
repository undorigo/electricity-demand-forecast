"""How a forecast is scored.

- RMSE: the typical miss in MWh, with large misses weighing more. The main score.
- MAE: the average miss in MWh.
- R²: the share of the ups and downs in demand that the forecast explains.
- overfit ratio: test RMSE divided by training RMSE. Above 1 means the model
  fits the years it learned from better than new ones; a warning sign, not a grade.
- vs naive: how much smaller the RMSE is than that of the naive rule "same hour
  last week", on exactly the hours where that rule has a value.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# Test RMSE in MWh as notebook 06 (tag capstone-2026-03) printed it, on the team's own
# download, rounded to the MWh. The reproduction is checked against these.
NOTEBOOK_06_RMSE = {
    "Linear regression": 5_371,
    "Random forest": 3_201,
    "XGBoost": 2_310,
    "LightGBM, 10 models, trees chosen on 2023": 2_241,
    "LightGBM, 10 models, as in notebook 04": 2_239,
}


def scores(y_true, y_pred) -> dict[str, float]:
    return {
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "r2": float(r2_score(y_true, y_pred)),
    }


def naive(y: pd.Series) -> pd.Series:
    """Same hour one week before the target hour. Empty for the window's first week."""
    return y.shift(168)


class Table:
    """The comparison table: one row per model, all scored on the same test hours."""

    def __init__(self, y_train: pd.Series, y_test: pd.Series):
        self.y_train, self.y_test = y_train, y_test
        guess = naive(y_test)
        self.mask = guess.notna().to_numpy()
        self.naive = scores(y_test[self.mask], guess[self.mask])
        self.rows = [{"model": "Naive: same hour last week", "chosen_on": "nothing to choose",
                      "test_rows": int(self.mask.sum()), **self.naive,
                      "overfit_ratio": np.nan, "vs_naive": 0.0}]

    def add(self, model: str, chosen_on: str, train_pred, test_pred) -> dict:
        test_pred = np.asarray(test_pred)
        test = scores(self.y_test, test_pred)
        train = scores(self.y_train, train_pred)
        same = scores(self.y_test[self.mask], test_pred[self.mask])
        row = {"model": model, "chosen_on": chosen_on, "test_rows": len(self.y_test), **test,
               "overfit_ratio": test["rmse"] / train["rmse"],
               "vs_naive": same["rmse"] / self.naive["rmse"] - 1}
        self.rows.append(row)
        return row

    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.rows)
