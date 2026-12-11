# Sample data

`merged_hourly_2025.csv.gz` holds one year of the merged hourly dataset the notebooks work with, so you can explore the data without the full download.

- **Rows:** 8,760, every hour of 2025 in UTC, with no gaps.
- **Columns:** 49. The values are copied unchanged from `merged_data_2016_2026_hourly_id_utc.csv`, the file that `notebooks/01_data/07_merge_and_holiday_features.ipynb` writes. Two of its columns are left out: `crude_oil_price_usd` and its gap flag `is_missing`. The oil prices came from a source whose terms do not allow passing the data on.
- **Size:** 0.96 MB compressed, 3.0 MB unpacked. pandas reads it as it is:

```python
import pandas as pd
df = pd.read_csv("data/sample/merged_hourly_2025.csv.gz", parse_dates=["timestamp"])
```

A year is enough to explore demand, prices and weather through every season. It is not enough to train the models: they learn from 2016 to 2023 and need the full dataset (see "Reproducing it" in the main README).

## Columns

| Columns | What | Unit | Source |
|---|---|---|---|
| `timestamp` | Start of the hour | UTC | |
| `grid_load_mwh` | Grid load: electricity drawn from the public grid. This is what the models forecast. | MWh | SMARD |
| `grid_load_incl_hydro_pumped_storage_mwh` | Grid load including pumped-storage consumption | MWh | SMARD |
| `hydro_pumped_storage_mwh` | Pumped-storage consumption | MWh | SMARD |
| `residual_load_mwh` | Grid load minus wind and solar generation | MWh | SMARD |
| `day_ahead_price_euro_per_mwh` | Day-ahead price, Germany/Luxembourg | €/MWh | SMARD |
| `clustera_*`, `clusterb_*`, `clusterc_*` | 13 weather variables, each averaged over the grid points of one of three weather regions | °C, %, hPa, mm, W/m², m/s, degrees | Open-Meteo |
| `is_holiday`, `is_pre_holiday`, `is_post_holiday`, `is_bridge_day` | The German calendar day is a nationwide public holiday, the day before one, the day after one, or a bridge day (a Friday after or a Monday before a holiday) | True / False | computed with the `holidays` package |

The 13 weather variables are cloud cover, diffuse radiation, direct normal irradiance, direct radiation, precipitation, sea-level pressure, relative humidity at 2 m, shortwave radiation, temperature at 2 m, and wind direction and wind speed at 10 m and 100 m. The weather regions come from clustering 24 grid points over Germany and its borders, in `notebooks/01_data/06_cluster_weather_regions.ipynb`:

- **Region A:** four points at 55.0° N, over the North Sea and the Baltic, so its temperatures stay milder than on land
- **Region B:** ten points in the north, 53.5° N to 55.0° N
- **Region C:** ten points in the south, 47.5° N to 49.0° N

No grid point lies between 49.0° N and 53.5° N, so central Germany has no weather point of its own.

## Sources and licences

- Electricity data: Bundesnetzagentur | [SMARD.de](https://www.smard.de), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Weather data by [Open-Meteo.com](https://open-meteo.com), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The holiday flags were derived in this project. The sample has been changed from the sources only by merging, averaging the weather into regions, converting time to UTC, and selecting 2025.
