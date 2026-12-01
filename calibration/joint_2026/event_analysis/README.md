# Event analysis: drivers of runoff, soil movement and sediment concentration (December 2026)

A statistical analysis of event data from the ten contour-bay catchments at Greenmount, Greenwood and Wallumbilla. No model is involved. It is separate from the Watbal2026 model test in `../`.

Rerun on 1 December 2026 on the corrected event table. Greenwood suspended sediment, rills and fans were corrected; in the earlier compile, Greenwood bedload looked negligible. This replaces the November workbooks `contour_bay_impacts.xlsx` and `cover_water_quality.xlsx`.

## Files
- `three_site_events.csv`: the compiled event table (see below).
- `event_statistics_summary_corrected.xlsx`. Sheets:
  - Summary;
  - Drivers;
  - Cover & roughness;
  - Intensity;
  - Sites & bedload;
  - Load concentration;
  - Old vs new (what changed from the November analysis);
  - Caveats.
- `event_stats.py`: fits the models and writes `event_stats.json`.
- `make_event_stats_xlsx.py`: builds the workbook from `event_stats.json`.

## Main findings
| Condition (typical range) | Runoff | Soil movement | Total conc. | TSS |
|---|---|---|---|---|
| Rain 25 → 50 mm | +153% | +207% | +44% | n.s. |
| 10-day prior rain 20 → 80 mm | +83% | +70% | n.s. | n.s. |
| Cover 5 → 50% | −38% | −74% | −72% | −56% |
| Roughness 1 → 3 (events with a record) | −37% | n.s. | n.s. | n.s. |

The table comes from log-linear models with site as a factor; n.s. = not significant (95% bootstrap interval over storms).

- **Cover sets concentration.** Comparing catchments within the same storm:
  - −3.4% per 1% cover for total concentration and −2.0% for TSS, significant at each site;
  - over 60% cover gives −91% total concentration and −78% TSS compared with under 10%.
- **Roughness reduces runoff, not concentration.** Within storms it has no effect on concentration at any site. This changed from the November analysis.
- **Rain depth raises total concentration as a stand-in for intensity.** At Greenwood and Wallumbilla the effect disappears once I30 is included.
- **Intensity (Greenwood and Wallumbilla; not operational):**
  - I30 15 → 40 mm/h: +55% soil movement;
  - peak runoff 2.5 → 10 mm/h: +250% soil movement (R² 0.35 → 0.59);
  - daily-only predictions: observed ÷ predicted is 0.43 in gentle storms (I30 under 15 mm/h) and 1.76 in intense ones (over 40 mm/h).
- **Bedload share of total soil movement:**
  - Greenmount 88%, Greenwood 79%, Wallumbilla 46% (a lower bound: rill and fan records are partial);
  - the suspended share rises with cover, from 0.11–0.17 under burnt to 0.74 under Greenwood zero till.
- **A few events carry most of the load.** The largest 10% of events carry 77% of soil movement; the five largest Greenwood events carry 65%.

## three_site_events.csv
One row per site × treatment (× bay at Greenwood and Wallumbilla) × day with runoff or soil movement. 529 rows from 188 storms.

**Sources**
- Greenmount: `greenmount/events_runoff_sediment.csv` from the package, with corrections.
- Greenwood: Greenwood_events_clean.csv (8 Nov 2026):
  - crop-period rows take the bay's preceding fallow treatment;
  - blank runoff and sediment are taken as 0;
  - Bay 4 (opportunity crop) is excluded.
- Wallumbilla: Wallumbilla_events_clean.xlsx (8 Nov 2026):
  - its dates were stored in the Excel 1904 system, so +1463 days gives the storm day;
  - treatment groups the surface condition: Z = Min till; Scarify, Blade, Chisel and Dimpled = Tilled; Pasture separate;
  - soil movement = suspended + rill + fan where rills and fans were measured, otherwise suspended only.

**Columns**
- `site`, `date`, `treatment`, `surface_condition`, `bay`;
- `soil`, `slope_pct`, `slope_length_m`, `LS`;
- `rain_mm`, `rain_prev10d_mm`, `i30_mm_h`, `ei30`;
- `runoff_mm`, `peak_runoff_mm_h`;
- `soil_movement_t_ha`, `rills_t_ha`, `fans_t_ha`, `suspended_sediment_t_ha`;
- `total_conc_g_l`, `suspended_conc_g_l` (load ÷ runoff × 100);
- `cover_pct`, `cover_source`, `roughness_1_5`, `roughness_source`.

**Dates**
- Greenwood and Wallumbilla dates are storm days. The climate files book the rain to the next 9 am reading, so model comparisons shift these events by +1 day.
- Greenmount dates follow the package.

**Gaps**
- Greenmount has no I30, EI30 or peak runoff records, and no 10-day prior rain in the table (the script computes it from `greenmount/daily_climate.csv`).
- Roughness is missing for Greenmount Burnt.
- Rain since tillage is not in the table.

**Not yet reconciled with the package.** `greenwood/events_runoff_sediment.csv`, used by the model calibration, is the earlier Greenwood compile, recorded by day. The corrected table records multi-day storms as one event, for example 6–8 Feb 1981 and 21–23 Jun 1983. Over the record, the two runoff totals agree within 4% for each treatment. Soil movement and suspended sediment differ:

| Treatment | Soil movement, package (t/ha) | Soil movement, corrected (t/ha) | Suspended, package (t/ha) | Suspended, corrected (t/ha) |
|---|---|---|---|---|
| Burnt | 194 | 211 | 27.7 | 35.4 |
| Incorporated | 50 | 60 | 9.8 | 15.4 |
| Mulch | 24 | 36 | 5.1 | 7.9 |
| Zero till | 13 | 12 | 6.1 | 8.6 |

The calibration therefore used the earlier, lower Greenwood sediment loads.
