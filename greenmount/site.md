# Greenmount contour bay catchment study, 1976–1993

Project code SMPG. Full description, photographs and methods: `docs/Greenmount_background.docx`.

## Site
| | |
|---|---|
| Location | "Marylands", 1.3 km north-east of Greenmount, Queensland. 27°46′43.4″S, 151°54′56.5″E (−27.7787, 151.9157). 500 m elevation, northerly aspect |
| Soil | Black earth (Ug 5.15), Irving clay association, from basalt. Strongly self-mulching, gross cracking when dry |
| Catchments | Five contour bay catchments, 0.71–1.44 ha (gauging stations AB42204–AB42208) |
| Slope / slope length | 6–7 % / 60–65 m (LS ≈ 1) |
| Channel | 250 m at 0.3 % to a grassed waterway |
| Runoff measurement | Four 0.61 m (2′) H-flumes and one 90° V-notch weir (Bay 0); 5-minute stage, summed to daily (9am–9am) |
| Sediment | Rising-stage samplers for suspended concentration; total soil movement from rill and fan volumes after each major event |
| Co-operator | Mr Terry Cuskelly |

| Bay | Station | Area (ha) | Structure |
|---|---|---|---|
| 0 | AB42204 | 0.711 | 90° V-notch weir |
| 1 | AB42205 | 1.320 | 2′ H-flume |
| 2 | AB42206 | 1.218 | 2′ H-flume |
| 3 | AB42207 | 1.157 | 2′ H-flume |
| 4 | AB42208 | 1.436 | 2′ H-flume |

## Treatments
Four bays in winter wheat with a summer fallow, one bay in summer crop (later pasture). Treatments were rotated between bays (1976–80) to avoid bay effects. The four tillage treatments began in December 1978; before that the bays were under ordinary crop and fallow management.

| Treatment (this package) | Description | Runoff record with events |
|---|---|---|
| Burnt | Wheat, stubble burnt, bare summer fallow | Oct 1976 – May 1990 |
| Incorporated | Wheat, disc tillage, stubble incorporated | Oct 1976 – Feb 1991 |
| Mulch | Wheat, blade tillage, stubble mulch | Sep 1978 – May 1990 |
| Zero till | Wheat, herbicide weed control (labelled minimum tillage in some tables) | Feb 1980 – Feb 1991 |
| Pasture | Perennial pasture, 1987–90 | |
| Summer crop | Sorghum, sunflower or maize bay (from version 1.1) | |

## Files
| File | Content | Period |
|---|---|---|
| `daily_climate.csv` | Site rainfall (pluviograph) added to SILO base data | 1976–1993 |
| `events_runoff_sediment.csv` | Event rain, runoff, total soil movement, suspended load, by treatment, from the event summary sheets (version 1.1) | 1976–1993 |
| `event_sheets/` | Event summary sheets G1–G84 and the event × bay table they were built from (see below) | 1976–1991 |
| `hydrographs/` | Runoff hydrographs from the digitised recorder charts (RRUMS point-break file), as readable tables (see below) | Oct 1976 – Feb 1992 |
| `cover.csv` | Total cover and roughness class; values from the site cover file and from each treatment file (`source` column) | 1976–1993 |
| `soil_water.csv` | PAW 0–150 cm, recalculated 2012 using each bay's lower limit | Dec 1978 – May 1993 |
| `crops.csv` | Wheat plant, harvest and yield by treatment | 1976–1988 |
| `soil_layers.csv` | Four-layer soil description (PAWC 288 mm) | |
| `corrections.csv` | Changes made to the original records for version 1.0, with reasons (superseded by `event_sheets/events_by_bay.csv` for runoff and sediment) | |
| `model_files/` | Original input files, including per-treatment `.sim` files and vege descriptions | |

## Event summary sheets (version 1.1, Dec 2026)
From version 1.1 the event summary sheets (one sheet per event, by bay) are the authority for runoff, soil movement and suspended sediment. They are in `event_sheets/`:

| File | Content |
|---|---|
| `Greenmount_event_summary_sheets_G1-G84.xlsx` | The event summary sheets as kept by the investigators (source) |
| `events_by_bay.csv` | Every event × bay, with the sheet entry and the value used after the rules below; `rule_applied` records each change |
| `event_summary_agreed.xlsx` | One tab per event in the sheet layout, values as used; changed cells are shaded and carry the sheet entry in a comment |

Rules applied (agreed by D. Freebairn, Dec 2026):
- Negligible ("Negl", "neg", "negl 0.01"): soil movement 0.1 t/ha, suspended sediment 0.01 t/ha.
- Total soil movement = the book value or the suspended load, whichever is greater. Where there is no book value (combined events, "<1", blank) the suspended load is used.
- Trickle flow (T.F.) = 0.1 mm runoff. N.D = not determined (blank). Ranges ("5 to 7") take the midpoint.
- Suspended load left blank on a sheet with runoff and concentration recorded = runoff × concentration.
- Combined events (soil movement recorded once for several events) are split across the events by each bay's runoff.
- Multi-day events: each treatment's event total is split over the event's days by the runoff hydrographs where the recorder clocks agree (see Runoff hydrographs), otherwise in proportion to the daily rain in `daily_climate.csv`. Events whose runoff sat a day off the climate-file rain were moved to the rain day.
- `event_code` in the runoff file names the sheet(s) each value comes from. `n_bays` > 1 means bays sharing a treatment in that event were averaged.
Greenmount specifics:
- Decisions: G39 Mulch runoff 60.1 → 6.01 mm; G61 transcription error corrected (fans 1 and 3 t/ha, concentration 2415 and 7990 mg/L, total soil movement 1.3 and 3.5 t/ha); G51 dropped (duplicate of G50). Sheet suspended loads that differ from runoff × concentration were recalculated as runoff × concentration (16 bays).
- Combined events split by runoff: G38–G39 (G39 total), G40–G43 (G43 total, rest of 1–10 Mar 1982), G67–G68 (bay 1), G70–G73 (3–7 Apr 1988).
- Bays to treatments: names on the sheet where given. 1976–78 (G1–G12), before the tillage treatments began in Dec 1978: bay 1 is filed as Burnt and bay 2 as Incorporated for continuity only (bay 3 not included). Bay 2 was fallow from 22 Oct 1976, with 12 % cover, for a summer crop. Use these events with care when comparing treatments. Wheat in crop keeps the previous fallow layout; standing stubble after harvest takes the next layout (both checked against the version 1.0 records). 1987–88 (G64–G76): bay 4 = Burnt, bay 3 = Incorporated, bay 2 = Mulch, bay 1 not used. Dec 1981 bay 4 (G32–G33) is labelled Zero-till on the sheets but was Incorporated, as it is from G34 (confirmed by D. Freebairn). Sorghum, sunflower and maize bays are `Summer crop`; pasture bays `Pasture`.
- Rows marked `source = package only` are runoff days in version 1.0 with no event sheet (kept unchanged).


## Runoff hydrographs (versions 1.1–1.3, Dec 2026)
The RRUMS point-break file holds the runoff hydrographs digitised from the recorder charts: 246 bay-events, Oct 1976 – Feb 1992.

| File | Content |
|---|---|
| `GRMT_point_break_runoff_RRUMS.txt` | Original RRUMS extract. Card 4: event header (date, run and bay, start time, total, duration). Card 5: break points (value, step minutes; −1.00 ends). Card 6: surface (crop, cover %, last operation, days since, roughness) |
| `hydrograph_events.csv` | One row per bay and event: start and end, runoff, peak and maximum 30-minute runoff rate, surface details, clock check |
| `hydrographs.csv` | One row per break point: time, step, runoff, rate, cumulative runoff |
| `Greenmount_hydrographs.xlsx` | The same data in Excel, with a Plot sheet: pick an event and the rate and cumulative runoff charts redraw for every bay |
| `rrums_daily/` | Original RRUMS daily runoff by treatment (Burnt, Incorp, Mulch, zero till), as extracted: 9am-to-9am sums of the hydrographs labelled by the start day. A few days differ from the hydrographs where bays' clocks differ; kept as a record, not used |
| `rebook_log.csv` | Which events were rebooked to 9am days from the hydrographs, and why the rest were not |

- Each bay's recorder kept its own clock, and some disagree by many hours (e.g. G54, April 1984). An event's clocks are taken to agree when the bays' times of peak runoff rate are within 3 h.
- Where they agree (13 events, including G23, G47B/G48 and G71), and no day would then have more runoff than the climate-file rain, the runoff table's split over days comes from the hydrographs (`source` = "event sheet; days from hydrograph"). Event totals are unchanged; soil movement and suspended load follow each sheet's runoff over the days. The other events keep the climate-rain split. G50 and G82 (rebooked in version 1.1) keep it from version 1.2: their recessions run past 9am, which would put more runoff than rain on the second day.
- The three records with bay code "A" (5 Feb 1980, 2 May 1983, 22 Jun 1983) are not matched to a bay; their nature is to be confirmed.
- Each card-5 value is the runoff rate at the end of its step written as depth (rate × step), not the depth in the step. The runoff between two points is the trapezoid of the two rates, starting from 0; the trapezoid total equals the RRUMS header total (within 0.5 % at all three sites), while the plain sum of the values is 1–10 % lower. From version 1.3 `hydrographs.csv` gives the rate at each point and the trapezoid depth and cumulative runoff, and `hydrograph_events.csv` gives `runoff_mm` (trapezoid), `header_runoff_mm` and `step_sum_mm`. Versions 1.1–1.2 used the plain sum.
- Most sheets (G1–G74, 128 bay-events) carry the plain sum, 1.5 % below the trapezoid total; from about 1986 many carry the header total. Sheet values are not changed. G42 (7 Mar 1982) is a single-value placeholder after a pluviograph fault: the label gives 6.04 mm for bay 0 (and 4.53, 1.23, 6.48, 4.66 mm for bays 1–4), but RRUMS treated each value as a rate and halved it, and the sheet carries the halved values (3.02 mm etc.). To be checked.
- Version 1.3 re-splits the rebooked events with the trapezoid depths: up to 0.5 mm moves between days (G67 Mulch, newly matched to its hydrograph, 1.5 mm); event totals are unchanged.

## Conventions and known issues
- Days not listed in `events_runoff_sediment.csv` within a treatment's measured period had no runoff.
- 1985 had no runoff events on any catchment: treat as zero. A stray Burnt row on 24 Dec 1985 in the original file has been removed.
- There was no Burnt treatment in 1989: treat Burnt as not measured from the 1988 harvest to the 1989 harvest, not as zero runoff.
- There was no Zero till treatment in 1988: treat it as not measured that year.
- Soil movement for the four events of 3, 4, 6 and 7 April 1988 (G70–G73) was measured once, after the last event. From version 1.1 it is split across the four events by runoff (version 1.0 recorded it on 3 April).
- Corrections made for version 1.0 are listed in `corrections.csv`; version 1.1 changes are in `event_sheets/events_by_bay.csv` (`rule_applied`). The files in `model_files/` are unchanged originals.
- Rain on event days is taken from `daily_climate.csv`.
- Suspended sediment of 0 with positive soil movement usually means the event was not sampled ("some smaller events not sampled").
- Roughness 0 means not recorded (scale is 1–5).
- Runoff allocation between consecutive days may vary (event summary sheets vs Hydstra input). From version 1.1 multi-day events are split by the climate-file rain (see above).
- The original treatment files also carry `EMC_ppm_DR_0_14`, a derived value (14 % of soil movement) used for model comparison. It is not measured and is not in the tidy CSVs.
- The soil-water sample on 17 Nov 1987 falls before the recorded harvest and is better treated as an in-crop sample.
- PAWC: 250 mm (text), 201 mm (April 1977 table), 288 mm (soil file used in modelling).

## Key references
- Freebairn DM, Boughton WC (1981) Surface runoff experiments in the eastern Darling Downs. Aust J Soil Res 19, 133–146.
- Freebairn DM, Wockner GH (1986) A study of soil erosion on vertisols of the eastern Darling Downs, Queensland. I and II. Aust J Soil Res 24, 135–158 and 159–172.
- Ciesiolka CC, Freebairn DM (1982) The influence of scale on runoff and erosion. Agric Eng Conf, Inst Eng Aust, Nat Conf Publ 82/8, 203–206.

## Custodian and funding
Principal investigator DM Freebairn; data managers DM Freebairn, GH Wockner. Queensland Department of Natural Resources / Department of Primary Industries (DPI base funding). Data custodian: Queensland Department of Natural Resources. The 2012 re-evaluation was supported by the Reef Rescue Water Quality R&D Program (RRRD011) and GRDC (RPS00002); those files state a CC BY-NC 3.0 AU licence and © State of Queensland 2012.
