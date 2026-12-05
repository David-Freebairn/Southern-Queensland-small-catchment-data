# Watbal2026 refit, December 2026 (version 1.1 data)

Model: Watbal2026, https://github.com/David-Freebairn/Watbal2026 (the refitted soil files went in with its pull request #9, 3 Dec 2026). Scored again on the version 1.3.1 data: statistics unchanged (see `CHANGELOG.md`).

The reference calibration refitted on the runoff and sediment rebuilt from the event summary sheets. Method as in `../README.md`, with these differences:
- **Runoff and soil water:** per site, CN (tilled; zero till keeps its offset in the soil file) is solved so runoff P:O = 1, and Cona minimises the PAW RMSE.
- **Sediment:** computed after the run, for runoff > 1 mm.
  - Soil movement = 16.52·exp(−b·cover%)·LS·K·Q/10; LS from slope and length (Greenmount 7 %, 60 m; Greenwood 5 %, 35 m; Wallumbilla 2 %, 100 m).
  - Suspended load = A·exp(−bs·cover%)·Q/100.
  - b and bs are shared by the three sites and fitted by differential evolution on Σ log(P:O)² + 0.25(1 − pooled 3-day NSE); K and A are then scaled so each site's P:O = 1.
- **Periods:** Greenmount to the end of 1986; Wallumbilla on `monitored` days to May 1996.

| | Greenmount | Greenwood | Wallumbilla |
|---|---|---|---|
| CN entered (tilled / zero till) | 76.2 / 83.4 | 82.1 / 89.6 | 80.2 |
| Cona | 6.99 | 6.41 | 6.17 |
| K | 0.597 | 0.459 | 0.482 |
| A | 12.51 | 10.77 | 14.87 |

Shared: b = 0.060, bs = 0.038.

**Fit.** Pooled 3-day NSE is 0.76 for runoff, 0.62 for soil movement and 0.55 for suspended load. Annual R² over 75 treatment-years is 0.73, 0.61 and 0.52.

The fit was made before the hydrograph day splits (versions 1.1–1.2: 13 Greenmount events, 2 Greenwood). With the same parameters on the version 1.2 data, pooled daily runoff NSE is 0.73 and 3-day NSE 0.78.

## Original model on original data vs 2026 model on cleaned data (version 1.2)
Pooled over the ten catchments, on the days present in both data versions (`original_vs_2026_model_and_data.csv`). The original model is the packaged HowLeaky-era soil files with capped AMC, no-stress fraction 0.2 and the PERFECT sediment curve, run with the 2026 vege files, through the 19 Nov 2026 engine (`scripts/original_model_runs.py`).

| | Original model, v1.0 data | Original model, v1.1 data | 2026 model, v1.0 data | 2026 model, v1.1 data |
|---|---|---|---|---|
| Runoff P:O | 1.19 | 1.19 | 0.97 | 0.97 |
| Runoff NSE, daily | 0.46 | 0.62 | 0.55 | 0.73 |
| Runoff NSE, 3-day | 0.67 | 0.71 | 0.74 | 0.78 |
| Soil movement NSE, daily | 0.53 | 0.55 | 0.55 | 0.57 |
| Suspended load NSE, daily | 0.45 | 0.47 | 0.47 | 0.51 |
| PAW RMSE (mm) | 52 | 52 | 36 | 36 |

The 2026 model was fitted to the v1.1 data, so its P:O near 1 is partly built in; NSE and PAW are the fairer comparison.

## Files
- `Watbal2026_refit_Dec2026.xlsx`: parameters, statistics and annual and event tables.
- `fit_statistics_by_catchment.csv`, `fit_statistics_pooled.csv`: fit statistics.
- `annual_obs_pred*.csv`, `annual_obs_vs_pred.png`: annual observed vs predicted.
- `event_obs_pred_all.csv`, `event_outliers_top5.csv`: event-scale results and the five largest outliers per site.
- `cumulative_*.png`: cumulative runoff and sediment.
- `monthly_obs_pred.csv`, `monthly_stats.csv`: monthly observed vs predicted by treatment, and their statistics (version 1.2 data).
- `soils/`: Watbal2026 soil files with the refitted values.
- `*.json`: parameters.
- `scripts/`: the code, with `cal_harness.py` as the entry point.

## Largest outliers
- Large storms are under-predicted: Feb 1980 (G21, A10) and Feb 1981 (G22–G23, A15).
- R68–R69 (1996) come after the runoff record degraded.
- A47 Burnt: 0.17 t/ha on the sheet against about 16 t/ha predicted. The sheet value stands: the storm had low intensity (I30 11 mm/h) and a low runoff peak (2 mm/h). A daily model has no intensity term, so it over-predicts events like this.
