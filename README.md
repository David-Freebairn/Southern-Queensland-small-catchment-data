# Queensland contour bay catchment benchmark data: Greenmount, Greenwood and Wallumbilla

These are long-term records from small contour bay catchments on cracking clay soils in southern Queensland, Australia. Each record has daily climate; runoff, soil movement and suspended sediment; and episodic soil water, surface cover and wheat yield, all under contrasting stubble and tillage management. The data were collected to relate soil surface condition to runoff, erosion and fallow water storage, and they form a benchmark for testing water-balance and water-quality models.

| Site | Lat, Long (decimal °) | Years | Soil | Catchments | Slope | Treatments | Rain (mm/yr) |
|---|---|---|---|---|---|---|---|
| Greenmount | −27.7787, 151.9157 | 1976–1993 | Black earth (Irving clay), basalt | 5 × 0.7–1.4 ha | 6–7 % | Stubble burnt, incorporated, mulch, zero till; pasture | ~730 |
| Greenwood (Acland) | −27.3150, 151.7353 | 1978–1984 | Grey clay (Moola clay) | 5 × 0.7–1.0 ha | 4–5 % | Stubble burnt, incorporated, mulch, zero till; summer crop | ~680 |
| Wallumbilla | −26.4828, 149.1014 | 1982–2000 | Brown clay (brown sodosol) | 4 × 2.4–5.9 ha | 1–3 % | Tilled, minimum till; pasture | ~580 |

## Layout
```
README.md               this file
data_dictionary.csv     every column: units, meaning, missing/zero conventions
datapackage.json        machine-readable description (Frictionless Data)
CITATION.cff            how to cite
LICENCE.md              CC BY 4.0 and attribution
<site>/
  site.md               location, catchments, treatments, methods, known issues, references
  daily_climate.csv
  daily_runoff_sediment.csv   (Wallumbilla: continuous daily)
  events_runoff_sediment.csv  (Greenmount, Greenwood: event days)
  cover.csv
  soil_water.csv
  crops.csv
  soil_layers.csv
  hydrographs/          runoff hydrographs from the recorder charts (RRUMS point-break), all three sites; Greenwood and Wallumbilla also pluviograph rain
  event_sheets/         event summary sheets (the authority for runoff and sediment from v1.1) and the event x bay table
  model_files/          original PERFECT / HowLeaky / Watbal2026 input files
  docs/                 full site background document (Word)
calibration/            reference Watbal2026 calibration (parameters, statistics, code); refit_dec2026/ is current
scripts/event_sheets/   code that builds the runoff and sediment tables from the event summary sheets
CHANGELOG.md            changes between versions
```

## Using the data
- **Tables.** The CSVs are tidy: one row per date and treatment, dates in ISO format, units in the column names. They are the reference copy. The files in `model_files/` hold the same data in model input format.
- **Treatments.** Treatments were rotated between unreplicated bays. The aim was a range of surface conditions, not a replicated treatment comparison.
- **Runoff and sediment records.**
  - From version 1.1 they are built from the event summary sheets kept by the investigators (`<site>/event_sheets/`), with the rules in each `site.md`. `event_code` names the sheet(s) behind each value.
  - Wallumbilla is a continuous daily record. 0 means no runoff only where `monitored` = 1; not every treatment had a bay every year.
  - Greenmount and Greenwood list event days only. Unlisted days within a treatment's measured period had no runoff.
  - Check each `site.md` for the measured periods and gaps.
  - A suspended sediment value of 0 when runoff occurred often means the event was not sampled.
- **Soil water** is PAW (0–150 cm) from nine cores per bay. Greenwood and Wallumbilla also have an "adjusted" series: all bays are set to the site mean at the start of each fallow. Use it to test fallow water accumulation, resetting simulated PAW at each fallow start.
- **Known limitation.** There are no rainfall-intensity data in this package. The original pluviograph records are held by the custodian.

## Model
These data are the calibration and test set for **Watbal2026**, a Python reimplementation of the PERFECT/HowLeaky soil water balance model: https://github.com/David-Freebairn/Watbal2026. The site soil files there (`Soils/Greenmount_Black_earth_2026*.soil`, `Greenwood_Grey_clay_2026*.soil`, `Wallumbilla_Brown_sodosol_2026.soil`) carry the parameters fitted in `calibration/refit_dec2026/` here, and their comments name the data version used. The crop files are in Watbal2026's `Vegetation descriptions/Contour bay catchments 2026/`.

## Provenance
- **Investigators and organisations.** Principal investigator DM Freebairn; data managers DM Freebairn and GH Wockner. Queensland Department of Natural Resources and Department of Primary Industries.
- **Original sources.** The data were compiled from field notes and the RRUMS and Hydstra databases (2007), and revised in 2012 and 2021.
- **Funding.** The 2012 re-evaluation was supported by the Reef Rescue Water Quality R&D Program (RRRD011) and GRDC (RPS00002).
- **Co-operating farmers.** Terry Cuskelly (Greenmount), Bill Bosse (Greenwood), and the Taylor family of "Fairlands" (Wallumbilla).

## Key publications
- Freebairn DM, Boughton WC (1981) Surface runoff experiments in the eastern Darling Downs. Aust J Soil Res 19, 133–146.
- Freebairn DM, Wockner GH (1986) A study of soil erosion on vertisols of the eastern Darling Downs, Queensland. I. Effect of surface conditions on soil movement within contour bay catchments. Aust J Soil Res 24, 135–158.
- Freebairn DM, Wockner GH (1986) II. The effect of soil, rainfall and flow conditions on suspended sediment losses. Aust J Soil Res 24, 159–172.
- Freebairn DM, Wockner GH, Hamilton NA, Rowland P (2009) Impact of soil conditions on hydrology and water quality for a brown clay in the north-eastern cereal zone of Australia. Aust J Soil Res 47, 389–402.
- Ghahramani A, Freebairn DM, Sena DR, Cutajar JL, Silburn DM (2020) A pragmatic parameterisation and calibration approach to model hydrology and water quality of agricultural landscapes and catchments. Environ Model Softw 130, 104733.

## Version
**Cite:** Freebairn, D.M. and Wockner, G.H. (2026). Queensland contour bay catchment benchmark data: Greenmount, Greenwood and Wallumbilla. Zenodo. All versions (resolves to the latest): [doi:10.5281/zenodo.24772738](https://doi.org/10.5281/zenodo.24772738). Version 1.3.1: [doi:10.5281/zenodo.24851074](https://doi.org/10.5281/zenodo.24851074). Version 1.1: [doi:10.5281/zenodo.24772739](https://doi.org/10.5281/zenodo.24772739). (Zenodo also holds a record labelled V1.3, tagged before the 1.3 changes were merged; it contains the version 1.2 files.)

Version 1.3.1, December 2026. Compiled by David Freebairn. Version 1.1 rebuilt runoff and sediment from the event summary sheets and refitted the reference calibration; version 1.2 added the Greenwood hydrographs and pluviograph records; version 1.3.1 adds the Wallumbilla hydrographs and rain records and reads the RRUMS runoff values as rates at all sites. See `CHANGELOG.md`. Version 1.0 was released in October 2026.
