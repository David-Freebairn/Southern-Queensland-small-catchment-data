# Event sheet scripts (version 1.1)

These scripts build the runoff and sediment tables from the event summary sheets. They are kept as a record of how the tables were made; paths at the top of each script may need editing.

| Script | Does |
|---|---|
| `extract_event_sheets.py`, `event_sheets_extract.py` | Read the one-tab-per-event workbooks into an event × bay table |
| `greenwood_authoritative.py` | Greenwood rules and decisions → `greenwood/event_sheets/events_by_bay.csv` |
| `event_rules.py` | Greenmount and Wallumbilla rules: combined-event groups, corrections, dropped events, date fixes, bay-to-treatment layout |
| `regenerate_site_series.py`, `regenerate_sim.py` | Event × bay table → daily series by treatment (CSV, and `.sim` for Greenwood) |
| `align_to_climate.py` | Splits multi-day events by climate-file rain and moves events a day off the rain day |
| `build_event_summary.py`, `build_site_summary.py` | `event_summary_agreed.xlsx` in the sheet layout |
| `compare_greenwood_sources.py`, `build_consistency_xlsx.py`, `compare_sheets_package.py` | Cross-checks against the version 1.0 records |
