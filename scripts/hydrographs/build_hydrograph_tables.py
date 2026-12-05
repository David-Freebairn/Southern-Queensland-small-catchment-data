"""Readable tables from an RRUMS point-break runoff file (digitised water-level recorder charts; Greenmount 1976-92,
Greenwood/Acland 1978-92, Wallumbilla 1983-95). Rates are at the break points; depths are trapezoid areas between them
(runoff_mm = trapezoid total, which matches the RRUMS header total; step_sum_mm = plain sum of the stored values).

Writes hydrograph_events.csv (one row per bay and event) and hydrographs.csv (one row per break point).
Usage: python build_hydrograph_tables.py <pointbreak.txt> <events_by_bay.csv> <out_dir>
"""
import sys, re, pandas as pd, numpy as np
from rrums_pointbreak import parse, match, peak

PB, EB, OUT = sys.argv[1:4]
E = pd.read_csv(EB, parse_dates=["date"])
R = match(parse(PB), E)
Eb = E.assign(bay=E.bay.astype(str)).set_index(["code", "bay"])

# clock check per event: times of peak runoff rate of bays with >= 1 mm within 3 h
clock = {}
for code in {r["code"] for r in R if r["code"]}:
    pk = [peak(r)[1] for r in R if r["code"] == code and r["runoff_mm"] >= 1]
    clock[code] = ("agree" if (max(pk) - min(pk)) <= pd.Timedelta(hours=3) else "disagree") if len(pk) >= 2 else "one bay only"

ev, pts = [], []
for r in R:
    code = r["code"]; sheet = Eb.loc[(code, r["bay"])] if code and (code, r["bay"]) in Eb.index else None
    if isinstance(sheet, pd.DataFrame): sheet = sheet.iloc[0]
    c6 = r["card6"]; m = re.search(r"([A-Z]{2})?\s+(\d+)\s+(\d+)\s*$", c6)
    rate = r["rate"]
    # max 30-min runoff rate
    t0, seg = 0, []
    for v, dt in r["inc"]: seg.append((t0, t0 + dt, v)); t0 += dt
    q30 = max([sum(v * max(0, min(b, s + 30) - max(a, s)) / (b - a) for a, b, v in seg if b > a) * 2 for s, _, _ in seg] or [0])
    ev.append(dict(event_code=code, date=r["date"].date(), bay=r["bay"], treatment=r.get("treatment"),
                   treatment_sheet=sheet["treatment_sheet"] if sheet is not None else None,
                   start=r["start"].strftime("%Y-%m-%d %H:%M"), end=(r["start"] + pd.Timedelta(minutes=sum(d for _, d in r["inc"]))).strftime("%Y-%m-%d %H:%M"),
                   duration_min=int(sum(d for _, d in r["inc"])), runoff_mm=round(r["runoff_mm"], 3), header_runoff_mm=r["header_mm"], step_sum_mm=round(r["stepsum_mm"], 3),
                   peak_rate_mm_h=round(max(rate or [0]), 2), max_30min_rate_mm_h=round(q30, 2), n_points=len(r["inc"]),
                   clock_check=clock.get(code, "no sheet match"), match_note=r.get("match_note"),
                   crop_code=c6[3:5].strip() or None if c6 else None,
                   cover_pct=pd.to_numeric(c6[5:12], errors="coerce") if c6 else np.nan,
                   last_operation=m.group(1) if m else None, days_since_operation=int(m.group(2)) if m else None,
                   roughness_1to5=int(m.group(3)) if m else None, rrums_label=r["label"], rrums_key=r["key"]))
    t, cum, el = r["start"], 0.0, 0
    base = dict(event_code=code, bay=r["bay"], treatment=r.get("treatment"), rrums_key=r["key"])
    pts.append(dict(**base, time=t.strftime("%Y-%m-%d %H:%M"), minutes_from_start=0, step_min=0, runoff_step_mm=0.0, rate_mm_h=0.0, cumulative_mm=0.0))
    for (v, dt), q in zip(r["inc"], r["rate"]):
        t += pd.Timedelta(minutes=dt); el += dt; cum += v
        pts.append(dict(**base, time=t.strftime("%Y-%m-%d %H:%M"), minutes_from_start=el, step_min=dt, runoff_step_mm=round(v, 4),
                        rate_mm_h=round(q, 3), cumulative_mm=round(cum, 3)))
pd.DataFrame(ev).to_csv(f"{OUT}/hydrograph_events.csv", index=False)
P = pd.DataFrame(pts); P.to_csv(f"{OUT}/hydrographs.csv", index=False)
print(len(ev), "hydrographs,", len(P), "points;", pd.DataFrame(ev).clock_check.value_counts().to_dict())
