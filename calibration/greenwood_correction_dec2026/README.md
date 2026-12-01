# Corrected Greenwood sediment loads and model results (1 December 2026)

The corrected Greenwood event loads (suspended sediment, rills and fans) are now in the package file `greenwood/events_runoff_sediment.csv`. This folder has the current Watbal2026 results against all three sites' observations, which now include those corrected loads. They supersede the Greenwood sediment results in `../joint_2026`, `../joint_2026/no_kl_nov2026` and `../paper_2026`. Those were fitted to the earlier, lower Greenwood loads.

## Data change
- Daily (9 am – 9 am) rain and runoff are unchanged.
- Soil movement and suspended sediment come from the corrected Greenwood event compile (`../joint_2026/event_analysis/three_site_events.csv`), which records each storm as a single event.
- Each storm's loads are spread over the package's daily rows for that storm in proportion to each day's runoff. A storm's daily rows are the storm day plus up to three following days, for the same treatment.
- Zero-runoff rill-survey rows have had their loads set to zero (Burnt 10 Dec 1980, Incorporated 19 Dec 1980), because those loads are now in the storm event.
- Script: `../scripts/gw_daily_from_events.py`.

| Greenwood | Soil movement (t/ha), earlier → corrected | Suspended (t/ha), earlier → corrected |
|---|---|---|
| Burnt | 194 → 211 | 27.7 → 35.4 |
| Incorporated | 50 → 60 | 9.8 → 15.4 |
| Mulch | 24 → 36 | 5.1 → 7.9 |
| Zero till | 13 → 12 | 6.1 → 8.6 |

## Model and parameters
- **Model:** Watbal2026 main as of 1 Dec 2026: the 2026 site soil files and the contour bay vege files, run continuously from 50% PAWC with no soil water resets.
- **Runoff and soil water parameters:** unchanged.
- **Soil movement:** 16.52·exp(−0.057·cover%)·LS·K·Q/10, for Q > 1 mm.
- **Suspended sediment:** A·exp(−0.0388·cover%)·Q/100, for Q > 1 mm.
- **Greenwood refit only:** K and A rescaled so Greenwood P:O = 1.
  - K: 0.451 → 0.537. This is now in the Watbal2026 Greenwood soil files.
  - A: 7.39 → 10.81 g/L.
- **Shared cover coefficients kept:** a joint refit with the corrected data gives 0.059 for soil movement and 0.038 for suspended, so the shared coefficients were left as they were (`shared_coefficient_check.json`).
- **Other sites unchanged:** Greenmount K 0.450, A 9.18; Wallumbilla A 13.87.

## Results (`fit_statistics.csv`)
| | Greenmount | Greenwood | Wallumbilla |
|---|---|---|---|
| Runoff P:O | 0.97–1.02 | 0.87–1.00 | 0.99–1.01 |
| Runoff 3-day NSE | 0.71–0.78 | 0.69–0.84 | 0.66–0.72 |
| Soil movement P:O | 0.80–1.06 | 0.87–1.73 | – |
| Suspended P:O | 0.92–1.37 | 0.80–1.14 | 0.86–1.13 |
| PAW RMSE (mm) | 28–50 | 28–45 | 35–38 |

- **Greenwood soil movement splits by treatment.** Zero till is now over-predicted (1.73) and burnt is under-predicted (0.87). With the corrected data the measured treatment spread is wider than one shared cover curve gives. Most of the burnt shortfall is the 6–7 February 1981 storm.
- **Greenwood runoff P:O is 0.87–1.00.** The cause is the 24 November change to the soil's top layers (CN and Cona were not refitted then), not this correction.

## Files
- `fit_statistics.csv`: runoff, soil movement, suspended sediment and PAW statistics by catchment.
- `sediment_parameters.json`: sediment parameters used, with the earlier values.
- `shared_coefficient_check.json`: joint refit of the shared cover coefficients.
- `cumulative_runoff.png`, `cumulative_soil_movement.png`, `cumulative_suspended_sediment.png`: cumulative observed and predicted, by catchment.
- `scripts/run_current.py`: model runs.
- `scripts/final_stats.py`: rescaling, statistics and figures.
- `scripts/sed_fit.py`: shared-coefficient check.

The scripts need the joint_2026 setup scripts and a Watbal2026 clone, and use absolute paths from the working environment.
