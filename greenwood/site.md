# Greenwood (Acland) contour bay catchment study, 1978–1984

Project code SMPA. Full description, photographs and methods: `docs/Greenwood_background.docx`.

## Site
| | |
|---|---|
| Location | Greenwood via Acland, 25 km north-west of Toowoomba, Queensland. 27°18′53.97″S, 151°44′06.96″E (−27.3150, 151.7353) |
| Soil | Grey clay (brigalow grey clay, Ug 5.16; Udic Chromustert; Moola clay association), from Walloon sandstone. Linear gilgai at 10–30 cm, salt bulge near 45 cm |
| Catchments | Five contour bay catchments, 0.72–1.00 ha |
| Slope / slope length | 4–5 % / 35–40 m (LS ≈ 0.6) |
| Channel | 220 m at 0.3 % to a grassed waterway |
| Runoff measurement | Five 90° V-notch weirs, 5-minute stage, summed to daily (9am–9am) |
| Sediment | Rising-stage samplers (some timed pump samples) for suspended concentration; total soil movement from rill and fan volumes after each major event |
| Co-operator | Mr Bill Bosse |

## Treatments
Four bays in winter wheat with a summer fallow, one bay in summer crop. Fallow treatments were rotated between bays to avoid bay effects. The design aimed to create a range of surface conditions, not to compare replicated treatments.

| Treatment (this package) | Description |
|---|---|
| Burnt | Wheat, stubble burnt, bare summer fallow |
| Incorporated | Wheat, disc tillage, stubble incorporated |
| Mulch | Wheat, blade or chisel tillage, stubble mulch |
| Zero till | Wheat, herbicide weed control, no tillage |
| Summer crop | Summer crop, chisel tillage, winter fallow (runoff and sediment from version 1.1) |

## Files
| File | Content | Period |
|---|---|---|
| `daily_climate.csv` | Site rainfall (pluviograph, 1978–84) with SILO Oakey Aero (−27.33, 151.62) for other variables and outside the study period | 1977–1984 |
| `events_runoff_sediment.csv` | Event rain, runoff, soil movement, sediment concentration, suspended load, by treatment, from the event summary sheets (version 1.1) | Sep 1978 – Apr 1984 (Zero till from Nov 1980) |
| `event_sheets/` | Event summary sheets A1–A47 and the event × bay table they were built from (see below) | 1978–1984 |
| `hydrographs/` | Runoff hydrographs and pluviograph rain from the digitised charts (RRUMS point-break files), as readable tables (see below) | Dec 1978 – Feb 1992 |
| `cover.csv` | Total cover, 27 dates | Sep 1978 – Apr 1984 |
| `soil_water.csv` | Adjusted PAW 0–150 cm, 18 dates | Dec 1978 – Mar 1984 |
| `crops.csv` | Wheat plant, harvest, yield (one site value per season) | 1979–1984 |
| `soil_layers.csv` | Six-layer soil description used in modelling (PAWC 258 mm) | |
| `model_files/` | Original PERFECT/HowLeaky/Watbal2026 input files | |

## Event summary sheets (version 1.1, Dec 2026)
From version 1.1 the event summary sheets (one sheet per event, by bay) are the authority for runoff, soil movement and suspended sediment. They are in `event_sheets/`:

| File | Content |
|---|---|
| `Greenwood_event_summary_sheets_A1-A47.xlsx` | The event summary sheets as kept by the investigators (source) |
| `events_by_bay.csv` | Every event × bay, with the sheet entry and the value used after the rules below; `rule_applied` records each change |
| `event_summary_agreed.xlsx` | One tab per event in the sheet layout, values as used; changed cells are shaded and carry the sheet entry in a comment |
| `source_consistency_check.xlsx` | Cross-check of the three earlier Greenwood sources |

Rules applied (agreed by D. Freebairn, Dec 2026):
- Negligible ("Negl", "neg", "negl 0.01"): soil movement 0.1 t/ha, suspended sediment 0.01 t/ha.
- Total soil movement = the book value or the suspended load, whichever is greater. Where there is no book value (combined events, "<1", blank) the suspended load is used.
- Trickle flow (T.F.) = 0.1 mm runoff. N.D = not determined (blank). Ranges ("5 to 7") take the midpoint.
- Suspended load left blank on a sheet with runoff and concentration recorded = runoff × concentration.
- Combined events (soil movement recorded once for several events) are split across the events by each bay's runoff.
- Multi-day events: each treatment's event total is split over the event's days in proportion to the daily rain in `daily_climate.csv`, so all treatments of one event fall on the same days. Events whose runoff sat a day off the climate-file rain were moved to the rain day.
- `event_code` in the runoff file names the sheet(s) each value comes from. `n_bays` > 1 means bays sharing a treatment in that event were averaged.
Greenwood specifics:
- Decisions: A14–A18 revised by D. Freebairn (30 Nov 2026); A15/A16 lumped soil movement split by runoff (Burnt 74.9 / 18.3 t/ha); A14 zero till 0.1 (Negl); A32–A37 period total (on A37) split by runoff over A35–A37; A21–22, A23–25 and A28–30 as on the sheets; A6 rain 57.3 mm as in the climate file (sheet 3.0). Sheet suspended loads that differ from runoff × concentration are kept as on the sheets.
- A47 (Burnt, 0.17 t/ha) is a low soil loss from a low-intensity storm (I30 11 mm/h, runoff peak 2 mm/h), checked by D. Freebairn; daily models over-predict it.
- The storm total of 26.8 mm on A2–A29 is a template carry-over in the sheets and is not used.
- Bays to treatments: bay 4 is the summer-crop bay throughout; crop-phase bays take the next fallow layout (checked against the version 1.0 records).
- `source_consistency_check.xlsx` compares the sheets with the earlier Hydstra-based record and the event statistics summary (29 Nov 2026).
- `model_files/Greenwood_runoff_sediment_2026.sim` is the current record (version 1.2) in `.sim` format; the original files are unchanged.


## Runoff hydrographs and pluviograph rain (versions 1.2–1.3, Dec 2026)
The Acland RRUMS point-break files hold the runoff hydrographs digitised from the water-level recorder charts (194 bay-events, Dec 1978 – Feb 1992) and the pluviograph rain (1,083 records, 1978–92). The event sheet runoff is the plain sum of each hydrograph's stored values (120 of 125 matched bay-events within 0.02 mm), about 1.2 % below the hydrograph total (see below).

| File | Content |
|---|---|
| `ACLD_point_break_runoff_RRUMS.DAT` | Original runoff extract. Card 4: event header (date, run and bay, start time, total, duration); card 5: break points (value = rate at the end of the step × step, step minutes; −1.00 ends); card 6: surface (crop, cover %, residue, last operation, days since, roughness) |
| `ACLD_point_break_rain_RRUMS.DAT` | Original rain extract. Card 1: header (date, run and gauge, start time, total, duration); card 2: break points (rain mm, step minutes). Gauge 0 = main pluviograph, B = bottom pluviograph, O = other. 'Additional rain' records have a total and duration only |
| `hydrograph_events.csv`, `hydrographs.csv` | Runoff: one row per bay and event, and one row per break point (as at Greenmount) |
| `rain_events.csv`, `rain_breakpoints.csv` | Rain: one row per record (total, duration, I30 where there are break points), and one row per break point (intensity, cumulative rain) |
| `Greenwood_hydrographs.xlsx` | Plot sheet: pick an event and the rate and cumulative runoff of every bay redraw, with the main pluviograph's rain |
| `rebook_log.csv` | Which events were split over days from the hydrographs, and why the rest were not |

- Bays 1–5 are the treatment bays; bay B is the bottom catchment (labelled ACLAND BOTTOM), not part of the trial. Records after April 1984, and Bosses bay (1986–92), have no event sheets.
- The main pluviograph's daily totals match `daily_climate.csv` when each 9am-to-9am day is labelled by the day it ends (r = 0.96; 0.26 with start-day labels). The climate file is the pluviograph record.
- Pluviograph I30 agrees with the sheet I30 within 10 % for 38 of 44 events checked.
- Runoff values are rates at the break points; depths between points are trapezoids (see Greenmount, Runoff hydrographs). Rain values are depths. From version 1.3 the hydrograph tables use the trapezoid depths (`runoff_mm`; `step_sum_mm` is the plain sum), and A12 and A45 are re-split with them (under 0.1 mm moves).
- Multi-day events are split over days from the hydrographs where the bays' clocks agree (peak times within 3 h) and no day would then have more runoff than rain: A12 and A45. The other events were already on the hydrograph days or keep the rain split. A38 (21–23 June 1983) keeps the rain split: its recession runs past 9am on 22 June.

## Conventions and known issues
- Days not listed in `events_runoff_sediment.csv` within the measured period had no runoff.
- Version 1.1 rebuilds runoff, soil movement and suspended sediment from the event summary sheets (above). This supersedes the 1 Dec 2026 correction (`calibration/greenwood_correction_dec2026`).
- Zero till was measured only from 1 November 1980; earlier rows are omitted.
- A sediment concentration of 0 alongside runoff usually means the event was not sampled.
- Soil water is the adjusted series: every bay is set to the site mean at the start of each fallow, then follows its own measured change.
- PAWC differs by source: 186 mm (background document, mean wettest − driest 1978–84), 240 mm (soil file comment), 258 mm (soil file layer sum). The 258 mm soil file was used in the 2026 calibration.

## Key references
- Freebairn DM, Wockner GH (1986) A study of soil erosion on vertisols of the eastern Darling Downs, Queensland. I. Effect of surface conditions on soil movement within contour bay catchments. Aust J Soil Res 24, 135–158.
- Freebairn DM, Wockner GH (1986) II. The effect of soil, rainfall and flow conditions on suspended sediment losses. Aust J Soil Res 24, 159–172.
- Freebairn DM, Boughton WC (1981) Surface runoff experiments in the eastern Darling Downs. Aust J Soil Res 19, 133–146.
- Ciesiolka CC, Freebairn DM (1982) The influence of scale on runoff and erosion. Agric Eng Conf, Inst Eng Aust, Nat Conf Publ 82/8, 203–206.

## Custodian
Principal investigator DM Freebairn; data managers DM Freebairn, GH Wockner. Queensland Department of Natural Resources / Department of Primary Industries. Data custodian: Queensland Department of Natural Resources (now the relevant Queensland Government department). Stated access policy: open access.
