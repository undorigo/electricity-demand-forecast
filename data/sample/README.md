# Sample data

`modeling_dataset_2025.csv.gz` is one year of `data/modeling_dataset.csv`, the file the models read: every hour of 2025, German calendar year. It lets notebooks 1 and 2 run without the full download. It is not enough to train the models, which learn from 2016 to 2023.

- **Rows:** 8,760, one per hour. Timestamps are the start of the hour in UTC, so the year runs from `2024-12-31T23:00Z` to `2025-12-31T22:00Z`.
- **Columns:** the dataset's 23, values rounded to two decimals. No value is missing.
- **Size:** 0.43 MB compressed. pandas reads it as it is:

```python
import pandas as pd
df = pd.read_csv("data/sample/modeling_dataset_2025.csv.gz", index_col="timestamp", parse_dates=True)
```

`just dataset` writes it, together with the full dataset.

## Columns

| Column | What | Unit | Source |
|---|---|---|---|
| `load_mwh` | Electricity used in Germany that hour, measured on the public grid (grid load). The models forecast this. | MWh | SMARD |
| `load_forecast_mwh` | The grid operators' own forecast of it, made the day before. No model uses it. | MWh | SMARD |
| `a_*`, `b_*`, `c_*` | Seven weather variables, each averaged over the grid points of one weather region | see below | Open-Meteo |

The weather variables: `temperature_2m` (°C), `relative_humidity_2m` (%), `wind_speed_10m` and `wind_speed_100m` (m/s), `shortwave_radiation` (W/m²), `precipitation` (mm), `cloud_cover` (%).

The regions are the team's grouping of the 24 grid points its download reached (listed in `src/config.py`):

- **a:** four points at 55.0° N, three of them at sea and one on Bornholm
- **b:** ten points in the north, at 53.5° N and 55.0° N
- **c:** ten points in the south, at 47.5° N and 49.0° N

## Sources and licences

- Electricity data: Bundesnetzagentur | [SMARD.de](https://www.smard.de), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Weather data by [Open-Meteo.com](https://open-meteo.com), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Changes from the sources: the weather is averaged over each region's points, everything is put on one hourly UTC index, values are rounded to two decimals, and only 2025 is kept.
