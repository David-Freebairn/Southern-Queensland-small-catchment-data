# Changelog

## 1.3.1 — December 2026
Released as v1.3.1: the GitHub release "V1.3" (4 Dec 2026, also on Zenodo) was tagged before these changes were merged and contains the version 1.2 files.

Wallumbilla runoff hydrographs and rain records added, and the RRUMS runoff values read correctly as rates at all three sites. Event totals are unchanged.

**Added**
- `wallumbilla/hydrographs/`: the Wallumbilla (station ROMA) RRUMS point-break files for runoff (190 bay-events, May 1983 – Feb 1995, all matched to sheets R1–R63) and rain (1,446 records from gauge 0 and instruments 1, 3 and R, 1983–96), as readable tables, an Excel workbook that plots any event's hydrographs with the rain, and the rebooking log.
- `hydrograph_events.csv` (all sites): `step_sum_mm` and `match_note` (records matched by date only: partial records after weir failures, sheet value differs).

**Changed**
- RRUMS runoff break points are rates, not depths. Each stored value is the rate at the end of its step times the step length; the runoff between points is the trapezoid of the two rates. The trapezoid totals equal the RRUMS header totals (within 0.5 %); the plain sums used in versions 1.1–1.2 are 1–10 % lower. `hydrographs.csv` now gives the rate at each point and trapezoid depths, and `runoff_mm` in `hydrograph_events.csv` is the trapezoid total. Rain break points are depths, as before.
- Matching hydrographs to sheets accepts either total: 24 more Greenmount bay-events (1982–90) are matched. Peak times are taken at the break points: G16 and Greenwood A44 now count as clocks disagreeing (neither was rebooked).
- Day splits re-run with the trapezoid depths. Greenmount: up to 0.5 mm moves between days in the 13 rebooked events, 1.5 mm for G67 Mulch (now matched to its hydrograph). Greenwood: under 0.1 mm (A12, A45; `Greenwood_runoff_sediment_2026.sim` updated).
- Wallumbilla: R11, R12, R19, R29, R49–R50, R51–R52 and R61 split over days from the hydrographs; 29 other events were already on the hydrograph days. R29 moves from 29 to 31 Jan 1987, onto the +2-day convention below.
- Wallumbilla's climate file is confirmed to carry the 'moved for modelling' shift: rain is labelled 2 days after the day the 9am-to-9am period starts (checked against the pluviographs in every year 1983–95). The runoff file follows the same days. Documented, not changed.

- Site coordinates corrected (D. Freebairn): Greenmount 27°46′43.4″S 151°54′56.5″E; Wallumbilla 26°28′57.9″S 149°06′05.2″E (Greenwood unchanged).

**Found, not changed (for checking)**
- Many sheets carry the plain sum of the stored values, about 1.2–1.5 % below the hydrograph total: Greenmount G1–G74 (most), Greenwood A1–A47, Wallumbilla R1–R29.
- Greenmount G42: a single-value placeholder after a pluviograph fault; RRUMS halved the values given in the label (6.04 mm on bay 0) and the sheet carries the halved values (3.02 mm).
- Wallumbilla R58 bay 2: hydrograph 11.87 mm, sheet 15.11 mm.

**Effect.** With the same model runs, daily runoff NSE is 0.73 on version 1.2 and 0.73 on version 1.3 (3-day 0.78 both); soil movement 0.55 and 0.55; suspended load 0.49 and 0.49.

## 1.2 — December 2026
Greenwood runoff hydrographs and pluviograph records added; the hydrograph day-split rule tightened at both sites. Event totals are unchanged.

**Added**
- `greenwood/hydrographs/`: the Acland RRUMS point-break files for runoff (194 bay-events, Dec 1978 – Feb 1992) and rain (1,083 records, 1978–92), as readable tables (`hydrograph_events.csv`, `hydrographs.csv`, `rain_events.csv` with I30, `rain_breakpoints.csv`) and an Excel workbook that plots any event's hydrographs with the rain.
- `greenwood/event_sheets/events_by_bay.csv`: a `series` column naming the treatment each bay's values went to (as at Greenmount).
- `scripts/hydrographs/rrums_rain.py`, `build_rain_tables.py`.

**Changed**
- A multi-day event is split over days from the hydrographs only if no day then has more runoff than the climate-file rain. Where a hydrograph's recession runs past 9am, the runoff belongs to the rain day for a daily model. Greenmount G50 and G82 therefore keep the rain split (version 1.1 split them from the hydrographs).
- Greenwood: A12 and A45 split over days from the hydrographs; all other Greenwood events were already on the hydrograph days, or their clocks could not be checked.
- Greenmount: five zero-runoff rows dropped by the version 1.1 rebooking restored.
- Greenwood's climate file labels each 9am-to-9am day by the day it ends (the pluviograph's daily totals match it with r = 0.96, against 0.26 for start-day labels); Greenmount's by the day it starts.

**Effect.** With parameters fitted to version 1.0, daily runoff NSE is 0.55 on the version 1.0 data and 0.73 on version 1.2 (3-day 0.74 and 0.78); soil movement 0.53 and 0.55; suspended load 0.46 and 0.49.

## 1.1 — December 2026
Runoff, soil movement and suspended sediment for all three sites are rebuilt from the event summary sheets (one sheet per event, by bay), which are now the authority. Climate, cover, soil water, crops and soils are unchanged.

**Added**
- `<site>/event_sheets/`: the sheets (G1–G84, A1–A47, R1–R69), `events_by_bay.csv` (every event × bay, sheet entry and value used, `rule_applied`) and `event_summary_agreed.xlsx` (sheet layout, changed cells shaded and commented).
- `greenwood/event_sheets/source_consistency_check.xlsx` and `greenwood/model_files/Greenwood_runoff_sediment_2026.sim`.
- `scripts/event_sheets/`, `scripts/hydrographs/`: the code that builds the tables.
- `calibration/refit_dec2026/`: Watbal2026 refitted on the version 1.1 data.
- Columns: `event_code` (all three runoff tables); `n_bays` and `source` (Greenmount, Wallumbilla); `soil_movement_t_ha` and `monitored` (Wallumbilla).

**Changed**
- Rules agreed with D. Freebairn: negligible = 0.1 t/ha soil movement and 0.01 t/ha suspended load; total soil movement = max(book value, suspended load); trickle flow = 0.1 mm; combined events split by runoff; multi-day events split by climate-file rain; sorghum, sunflower and maize bays = `Summer crop`. Site decisions are listed in each `site.md`.
- Events a day off the climate-file rain were moved to the rain day: G48 (−1 day), G74 (+1) and G76 (−1) at Greenmount; none at Greenwood or Wallumbilla.
- Greenmount: runoff hydrographs from the RRUMS point-break file added (`greenmount/hydrographs/`, with the RRUMS daily runoff files and an Excel workbook for plotting); 15 events whose recorder clocks agree split over 9am days from the hydrographs (G23, G47B/G48, G50 and G71 move most).
- Greenmount: G51 dropped (duplicate of G50); Summer crop and the 1987–88 bays added; G70–G73 soil movement split over the four events.
- Greenwood: Summer crop and the 1978 events (A1–A2) added; supersedes the 1 Dec 2026 sediment correction.
- Wallumbilla: treatment groups follow the sheets (chisel, dimpled and pitted = Tilled; mulch and blade = Min till); R30 dated 9 Nov 1987.

**Effect of the corrections.** The same Watbal2026 runs (parameters fitted to version 1.0) were scored against both versions on the days common to both, pooled over the three sites. Daily runoff NSE rises from 0.55 to 0.72; 3-day NSE from 0.74 to 0.78. Daily soil movement NSE rises from 0.53 to 0.54 and suspended load from 0.46 to 0.49. Most of the gain comes from the timing fixes: the event sheets before those fixes score 0.47.

## 1.0 — October 2026
First release.
