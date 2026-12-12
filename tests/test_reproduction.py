"""The full model comparison gives the recorded results. Slow: `just test-slow`.

- On the team's own merged file, the code in src/ gives notebook 06's figures
  (tag capstone-2026-03) to within 2 MWh. Notebook 06 printed whole MWh and ran on
  older numpy and pandas; with today's versions, the clean LightGBM ensemble lands
  under 2 MWh away. That file is not public: set TEAM_CSV to its path.
- On the rebuilt dataset, it gives the figures in reports/reproduction.csv.
"""

import os

import numpy as np
import pandas as pd
import pytest

from scripts import reproduce
from src import config as cfg
from src import data, evaluate

pytestmark = pytest.mark.slow

NOTEBOOK_06 = evaluate.NOTEBOOK_06_RMSE


def quiet(*_):
    pass


def test_team_file_gives_notebook_06():
    path = os.environ.get("TEAM_CSV")
    if not path:
        pytest.skip("set TEAM_CSV to the team's merged file to run this check")
    table, _ = reproduce.run(reproduce.team_csv_frame(path), log=quiet)
    table = table.set_index("model")
    got = table["rmse"].reindex(list(NOTEBOOK_06))
    np.testing.assert_allclose(got, list(NOTEBOOK_06.values()), atol=2)


def test_rebuilt_dataset_gives_the_report():
    if not cfg.DATASET.exists():
        pytest.skip("run `just pull` and `just dataset` first")
    expected = pd.read_csv(cfg.REPORTS / "reproduction.csv").set_index("model")
    got, _ = reproduce.run(data.team_frame(data.read()), log=quiet)
    got = got.set_index("model")
    assert list(got.index) == list(expected.index)
    for col in ("rmse", "mae"):
        np.testing.assert_allclose(got[col], expected[col], rtol=1e-3)
    np.testing.assert_allclose(got["r2"], expected["r2"], atol=1e-4)
