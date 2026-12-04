# Wallumbilla contour bay catchment study, 1982–2000

Full description, photographs, methods and related documents: `docs/Wallumbilla_background.docx`.

## Site
| | |
|---|---|
| Location | "Fairlands", Wallumbilla, 45 km east-north-east of Roma, Maranoa region, Queensland. 26°28′57.9″S, 149°06′05.2″E (−26.4828, 149.1014). The climate file header gives −26.28, 149.06, which is degrees.minutes, not decimal degrees |
| Soil | Brown clay (brigalow brown clay; brown sodosol in the model files), from glauconitic lithic sandstone. Hard-setting surface that seals quickly |
| Catchments | Four contour bay catchments, 2.4–5.9 ha |
| Slope / slope length | 1–3 % / 60–140 m |
| Channel | 290–660 m at 0.22 % to a grassed waterway |
| Runoff measurement | Four trapezoidal weirs |
| Sediment | Rising-stage samplers for suspended sediment. Total soil movement was not measured (rills and fans too indistinct on these slopes) |
| Climate | Mean annual rainfall 577 mm (1983–2000), 70 % Oct–Mar; pan evaporation ~2000 mm |
| Co-operators | Viv and Barbara Taylor, Rowan and Michael Taylor, "Fairlands"; Roma DPI (Gus Hamilton, Phil Rowland) |

| Bay | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Area (ha) | 3.7 | 4.0 | 5.9 | 2.4 |
| Slope (%) | 1–3 | 1–3 | 1–2 | 1–3 |
| Slope length (m) | 80–140 | 80–140 | 100–130 | 60–130 |
| Channel length (m) | 460 | 355 | 660 | 290 |
| Established | 14/12/1982 | 14/12/1982 | 14/12/1982 | 13/8/1985 |
| Reliable record | 1982–95 | 1982–95 | 1982–95 | 1985–95 |

## Treatments
Wheat sown annually (median 1 June), harvested early November; crop failures in 1987 and 1994. Treatments were applied by the farmer. Stubble was usually too light to burn and zero till was rarely practical, so differences between the two cropped treatments were subtle. Pasture (buffel grass and snail medic) was established in Bay 2 in 1990 and Bay 1 in 1996, and grazed Dec–Mar.

| Treatment (this package) | Original labels | Description |
|---|---|---|
| Tilled | Till, Tilled, Scarify, Chisel; event sheets: Scarifier, Incorp, Chisel, Dimpled, Pitted | Conventional tillage after wheat |
| Min till | ConTill, Min till, Mintill; event sheets: Min-Till, No-Till, Zero-Till, Mulch, Blade | Conservation/minimum tillage after wheat |
| Pasture | Pasture; event sheets: Pasture, Weedy Pasture | Buffel grass pasture, from 1990 |

## Files
| File | Content | Period |
|---|---|---|
| `daily_climate.csv` | Site rainfall with SILO data for other variables | 1982–2000 |
| `daily_runoff_sediment.csv` | Continuous daily rain, runoff, soil movement and suspended sediment load by treatment, from the event summary sheets (version 1.1), with a `monitored` flag | 1982–1997 (sheets May 1983 – May 1996) |
| `event_sheets/` | Event summary sheets R1–R69 and the event × bay table they were built from (see below) | 1983–1996 |
| `cover.csv` | Total cover, 74 dates | 1983–2000 |
| `soil_water.csv` | PAW and adjusted PAW 0–150 cm for Tilled (scarify and chisel bays), Min till and the site mean | 1982–1999 |
| `crops.csv` | Wheat plant, harvest, yield (one site value per season) | 1983–1999 |
| `soil_layers.csv` | Brown sodosol layers used in modelling | |
| `model_files/` | Original input files | |
| `hydrographs/` | Runoff hydrographs from the digitised recorder charts and the pluviograph rain (RRUMS point-break files), as readable tables (see below) | May 1983 – Feb 1995 (rain 1983–96) |

## Event summary sheets (version 1.1, Dec 2026)
From version 1.1 the event summary sheets (one sheet per event, by bay) are the authority for runoff, soil movement and suspended sediment. They are in `event_sheets/`:

| File | Content |
|---|---|
| `Wallumbilla_event_summary_sheets_R1-R69.xlsx` | The event summary sheets as kept by the investigators (source) |
| `events_by_bay.csv` | Every event × bay, with the sheet entry and the value used after the rules below; `rule_applied` records each change |
| `event_summary_agreed.xlsx` | One tab per event in the sheet layout, values as used; changed cells are shaded and carry the sheet entry in a comment |

Rules applied (agreed by D. Freebairn, Dec 2026):
- Negligible ("Negl", "neg", "negl 0.01"): soil movement 0.1 t/ha, suspended sediment 0.01 t/ha.
- Total soil movement = the book value or the suspended load, whichever is greater. Where there is no book value (combined events, "<1", blank) the suspended load is used.
- Trickle flow (T.F.) = 0.1 mm runoff. N.D = not determined (blank). Ranges ("5 to 7") take the midpoint.
- Suspended load left blank on a sheet with runoff and concentration recorded = runoff × concentration.
- Combined events (soil movement recorded once for several events) are split across the events by each bay's runoff.
- Multi-day events: each treatment's event total is split over the event's days by the runoff hydrographs where the recorder clocks agree (see Runoff hydrographs), otherwise in proportion to the daily rain in `daily_climate.csv`, so all treatments of one event fall on the same days. Events whose runoff sat a day off the climate-file rain were moved to the rain day.
- `event_code` in the runoff file names the sheet(s) each value comes from. `n_bays` > 1 means bays sharing a treatment in that event were averaged.
Wallumbilla specifics:
- Treatment groups (D. Freebairn): Min till = zero, no and minimum till, mulch, blade; Tilled = scarified, incorporated (and chisel, dimpled, pitted); Pasture = pasture and weedy pasture. Standing stubble, wheat and bare phases take the bay's next treatment. Bays sharing a group in one event are averaged (`n_bays`).
- `monitored` = 1 on days when a bay of that group was being recorded (between consecutive event sheets that both include it). Groups were not present every year (e.g. no Min till bay in 1990 or 1993–94): 0 runoff with `monitored` = 0 is not an observation.
- `soil_movement_t_ha` is new in version 1.1: total soil movement from the sheets (rills, fans and suspended load) for the events where it was recorded. Blank on an event day = not recorded.
- Decisions: R4 bay 1 suspended load 1.07 t/ha (sheet 10.7); R35 bay 3 concentration 10,000 mg/L (sheet 100,000); R30 dated 9 Nov 1987 (sheet 1981); combined events split by runoff: R2–R3, R10–R15 (16–26 Jul 1984), R19–R20 (bay 1), R55–R56, R60–R61. Sheet suspended loads that differ from runoff × concentration were recalculated (13 bays).
- Dates follow the version 1.0 record (usually the sheet date + 2 days, "moved for modelling" in the sheets), which matches the climate file. R64–R69 (Nov 1995 – May 1996) are included, although the sheets note the runoff record degraded after R63.
- The 2-day shift is in the climate file too: its rain is the site pluviograph's 9am-to-9am total labelled 2 days after the day the 24 h starts (rain from 9am on 2 May 1983 to 9am on 3 May is on 4 May). This holds in every year: the main gauge's daily totals (1983–92) correlate with the climate file at r = 0.96–1.00 at +2 days and below 0.5 at any other lag; instruments 1, 3 and R (1993–95) at 0.85–1.00 at +2 days. Runoff and climate rain are therefore on the same days, but both sit 2 days after the calendar date, also against the SILO temperature, radiation and evaporation in the climate file. The hydrograph and rain files in `hydrographs/` keep the real clock times.
- Days with runoff in version 1.0 but no event sheet are kept (`source = package only`).


## Runoff hydrographs and pluviograph rain (version 1.3, Dec 2026)
The Wallumbilla (station ROMA) RRUMS point-break files hold the runoff hydrographs digitised from the water-level recorder charts (190 bay-events, May 1983 – Feb 1995, R1–R63) and the rain records (1,446 records, 1983–96). All 190 hydrographs are matched to an event sheet.

| File | Content |
|---|---|
| `ROMA_point_break_runoff_RRUMS.DAT` | Original runoff extract. Card 4: event header (date, run and bay, start time, total, duration, label); card 5: break points (value, step minutes; −1.00 ends). The value is the runoff rate at the end of the step written as depth (rate × step), so depths between points are trapezoids (see Greenmount) |
| `ROMA_point_break_rain_RRUMS.DAT` | Original rain extract. Card 1: header; card 2: break points (rain mm, step minutes). Gauge 0 = main site gauge 1983–92 (the climate file's rain; includes daily 'additional rainfall' totals); 1, 3 and R = instruments 1, 3 and R, 1990–96 |
| `hydrograph_events.csv`, `hydrographs.csv` | Runoff: one row per bay and event, and one row per break point (as at Greenmount) |
| `rain_events.csv`, `rain_breakpoints.csv` | Rain: one row per record (total, duration, I30 where there are break points), and one row per break point |
| `Wallumbilla_hydrographs.xlsx` | Plot sheet: pick an event and the rate and cumulative runoff of every bay redraw, with the rain of the first gauge that recorded it |
| `rebook_log.csv` | Which events were split over days from the hydrographs, and why the rest were not |

- Checks: the decoded rates and times equal the RRUMS CSV exports at all 6,549 points; event totals, peak rates and peak times equal the RRUMS event report (184 bay-events); gauge 0 rain totals and maximum 30-minute intensities equal the report for all 173 events.
- Times are real recorder clock times; a start of "2740" in the RRUMS header is 03:40 the next day. The daily files carry the 2-day shift above.
- Sheet runoff: R1–R29 use the plain sum of the stored values, about 1.3 % below the hydrograph (trapezoid) total; from R30 (Nov 1987) the sheets use the RRUMS header total, which is the trapezoid total. Sheet values are not changed.
- Partial records: bay 1 of R18, R19, R20 and R21 (Dec 1984 – Jan 1985) stop when the weir failed; the sheets carry estimates (6, blank, 10 and 5 mm). R58 bay 2 (8 Dec 1993, pasture): hydrograph 11.87 mm, sheet 15.11 mm, to be checked. Records marked "simulation from peak height" (R2 bays 2–3, R32–R34 bay 2) were rebuilt from the peak stage. R47 and R48 note clock failures.
- Multi-day events are split over days from the hydrographs where the bays' clocks agree (peak times within 3 h) and no day would then have more runoff than rain: R11, R12, R19, R29, R49–R50, R51–R52 and R61 (up to about 2 mm on any day). R29 (29 Jan 1987) moves from 29 to 31 January: it was the one event not on the +2-day convention, and the climate file has 32 mm of rain on the 31st against 8.8 mm on the 29th. Another 29 events were already on the hydrograph days, which confirms the 2-day convention. R1, R8, R10, R47 and R62 keep the rain split (their recessions run past 9am).
- Instrument 1's daily totals for Dec 1995 – Jan 1996 match the climate file at +3 days rather than +2 (instrument 3 has no record then). No runoff hydrographs cover that period.

## Conventions and known issues
- The runoff record is continuous: 0 means no runoff observed only where `monitored` = 1; other zeros are infill. The November 2026 calibration used Tilled to Dec 1997 and Min till to Jun 1995; the December 2026 refit uses the `monitored` days to May 1996.
- Possible timing errors of ±1 day between rain and runoff (checked against the climate file for version 1.1: none found).
- Soil water: when bays changed treatment, the site mean PAW for that day appears on the next day. The adjusted series sets all bays to the site mean at the start of each fallow (about November). The lower limit for 0–10 cm is fixed at 20.9 % g/g for all bays.
- Soil water for the Tilled treatment has two series, one for the scarified bay and one for the chisel bay (`implement` column). Both belong to the Tilled runoff record. The November and December 2026 calibrations used the Chisel series.
- 1985 has two sowing dates (re-sown 16 June).

## Key references
- Freebairn DM, Wockner GH, Hamilton NA, Rowland P (2009) Impact of soil conditions on hydrology and water quality for a brown clay in the north-eastern cereal zone of Australia. Aust J Soil Res 47, 389–402.
- Freebairn DM, Cutajar J (2011) Howleaky assessment – Wallumbilla ROSL study. Report for RRRD011.
- Ghahramani A, Freebairn DM, Sena DR, Cutajar JL, Silburn DM (2020) A pragmatic parameterisation and calibration approach to model hydrology and water quality of agricultural landscapes and catchments. Environ Model Softw 130, 104733.

## Custodian
Principal investigator DM Freebairn; data managers GH Wockner, DM Freebairn. Queensland Department of Natural Resources / Department of Primary Industries. Data custodian: Queensland Department of Natural Resources. Stated access policy: open access (base data in HYDSTRA, Qld Govt only, and DARTS, open via Qld Globe). Files carry © State of Queensland (DERM) 2012.
