"""Readable tables from an RRUMS point-break rainfall file (Greenwood/Acland pluviographs 1978-92; Wallumbilla 1983-96).
Writes rain_events.csv (one row per rain record, with I30) and rain_breakpoints.csv (one row per break point).
Gauge codes: Greenwood 0 = main pluviograph (the climate file's rain), B = bottom pluviograph, O = other;
Wallumbilla 0 = main site gauge 1983-92 (the climate file's rain, incl. daily 'additional rainfall' totals), 1, 3, R =
instruments 1, 3 and R, 1990-96 (labels 'inst 1/3/R'; instrument 1 also 'Viv Taylor' charts).
Usage: python build_rain_tables.py <rain.DAT> <out_dir>"""
import sys, pandas as pd, numpy as np
from rrums_rain import parse, i30
F, OUT = sys.argv[1:3]
R = parse(F)
ev, pts = [], []
for r in R:
    dur = sum(d for _, d in r["inc"])
    ev.append(dict(date=r["date"].date(), gauge=r["gauge"], run=r["run"], start=r["start"].strftime("%Y-%m-%d %H:%M"),
                   end=(r["start"] + pd.Timedelta(minutes=dur)).strftime("%Y-%m-%d %H:%M"), duration_min=dur,
                   rain_mm=round(r["rain_mm"], 2), header_rain_mm=r["header_mm"],
                   I30_mm_h=round(i30(r["inc"]), 1) if not r["evenly_spread"] else np.nan,
                   break_points=not r["evenly_spread"], rrums_label=r["label"], rrums_key=r["key"]))
    t, cum = r["start"], 0.0
    pts.append(dict(rrums_key=r["key"], gauge=r["gauge"], time=t.strftime("%Y-%m-%d %H:%M"), minutes_from_start=0, step_min=0, rain_step_mm=0.0, intensity_mm_h=0.0, cumulative_mm=0.0))
    el = 0
    for v, dt in r["inc"]:
        t += pd.Timedelta(minutes=dt); el += dt; cum += v
        pts.append(dict(rrums_key=r["key"], gauge=r["gauge"], time=t.strftime("%Y-%m-%d %H:%M"), minutes_from_start=el, step_min=dt,
                        rain_step_mm=v, intensity_mm_h=round(v / dt * 60, 3) if dt else np.nan, cumulative_mm=round(cum, 3)))
E = pd.DataFrame(ev); E.to_csv(f"{OUT}/rain_events.csv", index=False)
P = pd.DataFrame(pts); P.to_csv(f"{OUT}/rain_breakpoints.csv", index=False)
print(len(E), "rain records;", E.gauge.value_counts().to_dict(), "; with break points:", int(E.break_points.sum()), ";", len(P), "points")
