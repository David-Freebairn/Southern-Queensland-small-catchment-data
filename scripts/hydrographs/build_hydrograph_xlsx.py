"""Excel version of a site's hydrographs with a 'Plot' sheet: pick an event from a list and the rate and
cumulative runoff charts redraw for every bay (and, at Greenwood and Wallumbilla, the pluviograph rain).
Runoff rates are plotted at their break points; rain intensities (step averages) at mid-step.
Usage: python build_hydrograph_xlsx.py <hydrograph dir> <out.xlsx> <greenmount|greenwood|wallumbilla>"""
import sys, pandas as pd, numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import ScatterChart, Reference, Series
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter as L

D, OUT, SITE = sys.argv[1:4]
import os
SITE_NAME = {"greenmount": "Greenmount", "greenwood": "Greenwood (Acland)", "wallumbilla": "Wallumbilla"}[SITE]
BAYS = {"greenmount": ["0", "1", "2", "3", "4", "A"], "greenwood": ["1", "2", "3", "4", "5", "B"], "wallumbilla": ["1", "2", "3", "4"]}[SITE]
GAUGES = {"greenwood": ["0"], "wallumbilla": ["0", "3", "1", "R"]}.get(SITE, ["0"])   # first gauge with records in the window
DEFAULT = {"greenmount": "G48", "greenwood": "A15", "wallumbilla": "R60"}[SITE]
BAY_LABEL = {"A": "A (unconfirmed)", "B": "B (bottom catchment)", "Rain": "Rain (pluvio)"}
E = pd.read_csv(f"{D}/hydrograph_events.csv", parse_dates=["start", "end", "date"])
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
E["rrums_label"] = E.rrums_label.fillna("").map(lambda s: ILLEGAL_CHARACTERS_RE.sub("", s))
P = pd.read_csv(f"{D}/hydrographs.csv", parse_dates=["time"])

# event id: the sheet code; records without one take the code of an overlapping record on the same day, else a dated id
E["event_id"] = E.event_code
for i in E.index[E.event_code.isna()]:
    r = E.loc[i]
    o = E[E.event_code.notna() & (E.date == r.date) & (E.start <= r.end) & (E.end >= r.start)]
    import re
    g = re.search(r"\(?([GAR])\s?(\d+)", r.rrums_label)
    E.loc[i, "event_id"] = (o.event_code.mode().iloc[0] if len(o) else
                            f"{g.group(1)}{g.group(2)} (RRUMS only)" if g else "RRUMS " + r.date.strftime("%Y-%m-%d"))
first = E.groupby("event_id").start.min().sort_values()
order = {k: i for i, k in enumerate(first.index)}
E["ord"] = E.event_id.map(order)
P = P.merge(E[["rrums_key", "event_id", "ord", "end"]], on="rrums_key")
# a closing zero at the end of each hydrograph, and the step mid-time for plotting the rate
last = P.sort_values("minutes_from_start").groupby("rrums_key").tail(1).copy()
last = last.assign(time=last.end, step_min=0, runoff_step_mm=0.0, rate_mm_h=0.0, minutes_from_start=last.minutes_from_start)
P = pd.concat([P, last]).drop(columns="end")
# rain from the main pluviograph (gauge 0) in a window around each event: 3 h before the first bay starts to its last end
if os.path.exists(f"{D}/rain_breakpoints.csv"):
    RB = pd.read_csv(f"{D}/rain_breakpoints.csv", parse_dates=["time"]); RE = pd.read_csv(f"{D}/rain_events.csv", parse_dates=["start", "end"])
    RB["gauge"] = RB.gauge.astype(str); RE["gauge"] = RE.gauge.astype(str)
    win = E.groupby("event_id").agg(s=("start", "min"), e=("end", "max"))
    rows = []
    for eid, w in win.iterrows():
        ov = RE[(RE.start <= w.e) & (RE.end >= w.s - pd.Timedelta(hours=3)) & RE.gauge.isin(GAUGES)]
        if ov.empty: continue
        g = min(ov.gauge, key=GAUGES.index); keys = ov[ov.gauge == g].rrums_key
        x = RB[RB.rrums_key.isin(keys)].sort_values("time").copy()
        if x.empty: continue
        x["cumulative_mm"] = x.rain_step_mm.cumsum()
        rows.append(pd.DataFrame(dict(rrums_key=x.rrums_key, event_code=None, bay="Rain", treatment=f"rain (gauge {g})", time=x.time,
                                      minutes_from_start=x.minutes_from_start, step_min=x.step_min, runoff_step_mm=x.rain_step_mm,
                                      rate_mm_h=x.intensity_mm_h.fillna(0), cumulative_mm=x.cumulative_mm, event_id=eid, ord=order[eid])))
    if rows:
        P = pd.concat([P] + rows, ignore_index=True); BAYS = BAYS + ["Rain"]
P["time_mid"] = P.time.where(P.bay != "Rain", P.time - pd.to_timedelta(P.step_min / 2, unit="min"))   # runoff: rate at the break point; rain: step mean at mid-step
P = P.sort_values(["ord", "bay", "time", "minutes_from_start"], kind="stable")
P["key"] = P.event_id + "|" + P.bay.astype(str)

# half a second added so Excel's hh:mm display (which truncates) shows the recorded minute
HALF = pd.Timedelta(milliseconds=500)
for c in ("time", "time_mid"): P[c] = P[c] + HALF
for c in ("start", "end"): E[c] = E[c] + HALF
first = first + HALF
wb = Workbook()
F = "Arial"; hdr = Font(name=F, bold=True, color="FFFFFF"); hfill = PatternFill("solid", fgColor="305496")
thin = Side(style="thin", color="BFBFBF")
def style_header(ws, row, n):
    for c in range(1, n + 1):
        x = ws.cell(row, c); x.font = hdr; x.fill = hfill; x.alignment = Alignment(wrap_text=True, vertical="center")

# ---------------- Data
wd = wb.active; wd.title = "Data"
cols = ["event_id", "bay", "treatment", "time", "time_mid", "minutes_from_start", "step_min", "runoff_step_mm", "rate_mm_h", "cumulative_mm", "rrums_key", "key"]
wd.append(cols); style_header(wd, 1, len(cols))
for r in P[cols].itertuples(index=False):
    wd.append([None if (isinstance(v, float) and np.isnan(v)) else (v.to_pydatetime() if isinstance(v, pd.Timestamp) else v) for v in r])
ND = len(P) + 1
for row in wd.iter_rows(min_row=2, max_row=ND):
    for c in row: c.font = Font(name=F, size=10)
    row[3].number_format = row[4].number_format = "dd/mm/yyyy hh:mm"
for c, w in zip("ABCDEFGHIJKL", [11, 5, 13, 17, 17, 10, 8, 10, 10, 11, 15, 14]): wd.column_dimensions[c].width = w
wd.freeze_panes = "A2"; wd.auto_filter.ref = f"A1:L{ND}"

# ---------------- Events
we = wb.create_sheet("Events")
ecols = ["event_id", "event_code", "date", "bay", "treatment", "treatment_sheet", "start", "end", "duration_min", "runoff_mm", "header_runoff_mm",
         "peak_rate_mm_h", "max_30min_rate_mm_h", "n_points", "clock_check", "crop_code", "cover_pct", "last_operation", "days_since_operation",
         "roughness_1to5", "rrums_label", "rrums_key"]
Es = E.sort_values(["ord", "bay"])
we.append(ecols + ["key"]); style_header(we, 1, len(ecols) + 1)
for r in Es[ecols].itertuples(index=False):
    vals = [None if (isinstance(v, float) and np.isnan(v)) else (v.to_pydatetime() if isinstance(v, pd.Timestamp) else v) for v in r]
    we.append(vals + [f"{r.event_id}|{r.bay}"])
NE = len(Es) + 1
for row in we.iter_rows(min_row=2, max_row=NE):
    for c in row: c.font = Font(name=F, size=10)
    row[2].number_format = "dd/mm/yyyy"; row[6].number_format = row[7].number_format = "dd/mm/yyyy hh:mm"
for i, w in enumerate([11, 10, 11, 5, 13, 16, 16, 16, 9, 9, 9, 9, 9, 8, 14, 6, 7, 7, 7, 7, 48, 15, 12], 1): we.column_dimensions[L(i)].width = w
we.freeze_panes = "B2"; we.auto_filter.ref = f"A1:{L(len(ecols)+1)}{NE}"

# ---------------- Event list (for the drop-down)
wl = wb.create_sheet("Event list")
wl.append(["event_id", "first start", "bays"]); style_header(wl, 1, 3)
for k, t in first.items():
    wl.append([k, t.to_pydatetime(), ", ".join(sorted(E[E.event_id == k].bay.astype(str)))])
NL = len(first) + 1
for row in wl.iter_rows(min_row=2, max_row=NL):
    for c in row: c.font = Font(name=F, size=10)
    row[1].number_format = "dd/mm/yyyy hh:mm"
wl.column_dimensions["A"].width = 18; wl.column_dimensions["B"].width = 17; wl.column_dimensions["C"].width = 14

# ---------------- Plot
wp = wb.create_sheet("Plot", 0)
wp["A1"] = f"{SITE_NAME} runoff hydrographs"; wp["A1"].font = Font(name=F, bold=True, size=14)
wp["A2"] = "Pick an event in the yellow cell (list, or type a code such as " + DEFAULT + "). The charts and the table redraw for every bay" + ("" if SITE == "greenmount" else ", with the pluviograph's rain") + "."
wp["A2"].font = Font(name=F, italic=True, size=10, color="595959")
wp["A4"] = "Event"; wp["A4"].font = Font(name=F, bold=True)
wp["B4"] = DEFAULT; wp["B4"].font = Font(name=F, bold=True, color="0000FF", size=12)
wp["B4"].fill = PatternFill("solid", fgColor="FFFF00"); wp["B4"].border = Border(thin, thin, thin, thin)
dv = DataValidation(type="list", formula1=f"='Event list'!$A$2:$A${NL}", allow_blank=False, showErrorMessage=True,
                    errorTitle="Unknown event", error="Pick an event from the list (sheet 'Event list').")
wp.add_data_validation(dv); dv.add("B4")
wp["C4"] = "First start"; wp["C4"].font = Font(name=F, bold=True)
wp["D4"] = f"=IFERROR(INDEX('Event list'!$B$2:$B${NL},MATCH($B$4,'Event list'!$A$2:$A${NL},0)),\"not found\")"
wp["D4"].number_format = "dd/mm/yyyy hh:mm"; wp["D4"].font = Font(name=F)

# per-bay summary table, rows 6-12
heads = ["Bay", "Treatment", "Sheet name", "Start", "Runoff (mm)", "Peak rate (mm/h)", "Max 30-min rate (mm/h)", "Clock check", "Cover (%)", "Points"]
src = {"Treatment": "E", "Sheet name": "F", "Start": "G", "Runoff (mm)": "J", "Peak rate (mm/h)": "L", "Max 30-min rate (mm/h)": "M",
       "Clock check": "O", "Cover (%)": "Q"}
for j, h in enumerate(heads, 1): wp.cell(6, j, h)
style_header(wp, 6, len(heads))
H0 = 30   # helper block starts on this row (below the charts)
NP = int(P.groupby("key").size().max())   # rows per bay in the helper block
for i, b in enumerate(BAYS):
    r = 7 + i
    wp.cell(r, 1, BAY_LABEL.get(b, b))
    key = f'$B$4&"|{b}"'
    for j, h in enumerate(heads[1:-1], 2):
        col = src[h]
        look = f"INDEX(Events!${col}$2:${col}${NE},MATCH({key},Events!$W$2:$W${NE},0))"
        wp.cell(r, j, f"=IFERROR(IF({look}=\"\",\"\",{look}),\"\")")
    wp.cell(r, 10, f"=COUNTIF(Data!$L$2:$L${ND},{key})")
    wp.cell(r, 4).number_format = "dd/mm/yyyy hh:mm"
    for j in (5, 6, 7): wp.cell(r, j).number_format = "0.00"
    for j in range(1, 11): wp.cell(r, j).font = Font(name=F, size=10); wp.cell(r, j).border = Border(thin, thin, thin, thin)
for j, w in enumerate([15, 13, 16, 17, 11, 11, 12, 14, 9, 8], 1): wp.column_dimensions[L(j)].width = w

# helper block: for each bay 4 columns (time_mid, rate, time_end, cumulative); rows past the end repeat the last point,
# bays without data sit at the event start with 0 so the axes are not stretched
wp.cell(H0 - 2, 1, "Chart data (formulas; do not edit)").font = Font(name=F, bold=True, color="595959")
wp.cell(H0 - 1, 1, "Row in Data / points:").font = Font(name=F, size=9, color="595959")
t0 = f"_xlfn.MINIFS(Data!$D$2:$D${ND},Data!$A$2:$A${ND},$B$4)"
for i, b in enumerate(BAYS):
    c0 = 2 + 5 * i   # columns c0..c0+3, one blank between bays
    key = f'$B$4&"|{b}"'
    st = wp.cell(H0 - 1, c0, f"=IFERROR(MATCH({key},Data!$L$2:$L${ND},0),0)")
    n = wp.cell(H0 - 1, c0 + 1, f"=COUNTIF(Data!$L$2:$L${ND},{key})")
    S, N = f"${L(c0)}${H0-1}", f"${L(c0+1)}${H0-1}"
    for j, h in enumerate(["time of rate", f"rate bay {b} (mm/h)", "time (end of step)", f"cumulative bay {b} (mm)"]):
        wp.cell(H0, c0 + j, h).font = Font(name=F, bold=True, size=9)
    for k in range(1, NP + 1):
        r = H0 + k
        idx = f"{S}+MIN({k},{N})-1"
        for j, col, fallback in [(0, "E", t0), (1, "I", "0"), (2, "D", t0), (3, "J", "0")]:
            c = wp.cell(r, c0 + j, f"=IF({N}=0,{fallback},INDEX(Data!${col}$2:${col}${ND},{idx}))")
            c.font = Font(name=F, size=9, color="808080")
            if j in (0, 2): c.number_format = "dd/mm hh:mm"
# legend names
for i, b in enumerate(BAYS):
    lab = "Rain (pluvio, mm/h or mm)" if b == "Rain" else None
    wp.cell(H0 - 3, 2 + 5 * i, f'="{lab}"' if lab else f'="Bay {b} "&IF(B{7+i}="","(no record)",B{7+i})').font = Font(name=F, size=9, color="808080")

def chart(title, ycol, xcol, ytitle, anchor):
    ch = ScatterChart(); ch.title = title; ch.style = 2; ch.height = 9; ch.width = 25
    ch.x_axis.title = "Time (recorder clock)"; ch.y_axis.title = ytitle
    ch.x_axis.number_format = "dd/mm hh:mm"; ch.x_axis.majorTickMark = "out"
    ch.roundedCorners = False; ch.legend.overlay = False; ch.legend.position = "r"
    ch.x_axis.delete = False; ch.y_axis.delete = False
    colours = ["1F77B4", "D62728", "2CA02C", "FF7F0E", "9467BD", "7F7F7F", "000000"]
    for i, b in enumerate(BAYS):
        c0 = 2 + 5 * i
        xs = Reference(wp, min_col=c0 + xcol, min_row=H0 + 1, max_row=H0 + NP)
        ys = Reference(wp, min_col=c0 + ycol, min_row=H0 + 1, max_row=H0 + NP)
        s = Series(ys, xs, title_from_data=False)
        from openpyxl.chart.series import SeriesLabel
        from openpyxl.chart.data_source import StrRef
        s.tx = SeriesLabel(strRef=StrRef(f"'Plot'!${L(c0)}${H0-3}"))
        s.marker.symbol = "none"; s.smooth = False
        s.graphicalProperties.line.solidFill = colours[i]; s.graphicalProperties.line.width = 19050
        if b in ("A", "Rain"): s.graphicalProperties.line.dashStyle = "dash"
        if b == "Rain": s.graphicalProperties.line.width = 12700
        ch.series.append(s)
    wp.add_chart(ch, anchor)
chart("Runoff rate", 1, 0, "Runoff rate (mm/h)", "A14")
chart("Cumulative runoff", 3, 2, "Cumulative runoff (mm)", "L14")   # side by side
wp.freeze_panes = "A5"

# ---------------- About
wa = wb.create_sheet("About")
notes = [
    (f"{SITE_NAME} runoff hydrographs", True),
    (f"Source: RRUMS point-break runoff file (digitised water-level recorder charts), D. Freebairn, as in the data package {SITE}/hydrographs/.", False),
    ("Plot: pick an event in cell B4. Each bay's runoff rate is plotted at its break points (RRUMS stores the rate at each point; depths between points are trapezoids, which give the RRUMS header totals); cumulative runoff at the same points. Rain intensity is the mean over each pluviograph step, plotted at mid-step.", False),
    ("Times are each bay's recorder clock. Some events' clocks disagree by hours (see Clock check: agree = bays' peak times within 3 h).", False),
    ("Treatment = the series used in the runoff table. Sheet name = name on the event sheet.", False),
    ("Events without a sheet match take the code of an overlapping record on the same day, else the code in the RRUMS label ('(RRUMS only)'), else 'RRUMS date'.", False),
    ("Data: one row per point (plus a closing zero). Events: one row per bay and event. Both can be filtered.", False),
] + {"greenmount": [("Greenmount: treatments began Dec 1978; 1976-78 labels are for continuity only. Bay A records (5 Feb 1980, 2 May 1983, 22 Jun 1983) are not matched to a bay; to be confirmed. G42 is a single-step placeholder after a pluviograph fault (label: simulated runoff 6.04 mm on bay 0), not a hydrograph.", False)],
      "greenwood": [("Greenwood: bay B is the bottom catchment (labelled ACLAND BOTTOM), not part of the treatment trial. Records after April 1984 (and Bosses bay, 1986-92) have no event sheets.", False),
                    ("Rain: the main pluviograph's break points (the climate file's rain) for 3 h before the first bay starts to the last bay's end, as intensity (mm/h) and cumulative rain (mm). 'Additional rain' records without break points are spread evenly over their duration.", False)],
      "wallumbilla": [("Wallumbilla: bays 1-3 from May 1983, bay 4 from February 1986; records to February 1995 (R63). Labels say ROMA (the station name in RRUMS). Records marked 'simulation from peak height' were rebuilt from the peak stage only; 'weir failure' records are incomplete.", False),
                      ("Rain: the first pluviograph with records 3 h before the first bay starts to the last bay's end, in the order gauge 0 (main site gauge, 1983-92, the climate file's rain), instrument 3, instrument 1, instrument R (1990-96). The gauge is named in the Treatment column. 'Additional rain' records without break points are spread evenly over their duration.", False),
                      ("Dates: these are real clock times. The data package's daily files (climate and runoff) carry Wallumbilla rain and runoff 2 days later (the 'moved for modelling' shift noted on the sheets): rain falling between 9am on the 2nd and 9am on the 3rd is on the 4th in daily_climate.csv.", False)]}[SITE]
for i, (t, b) in enumerate(notes, 1):
    wa.cell(i, 1, t).font = Font(name=F, bold=b, size=12 if b else 10)
wa.column_dimensions["A"].width = 140
wb.save(OUT)
print("rows", ND - 1, "events", NL - 1, "helper rows", NP)
