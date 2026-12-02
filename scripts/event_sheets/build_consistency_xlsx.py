import sys, pandas as pd, numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.formatting.rule import FormulaRule

S = sys.argv[1]  # scratch dir with m.csv etc
out = sys.argv[2]
m = pd.read_csv(f"{S}/m.csv"); ev = pd.read_csv(f"{S}/m_events.csv"); st = pd.read_csv(f"{S}/m_stats_rows.csv")
G = {'A16':'A15','A17':'A18','A21':'A22','A23':'A25','A24':'A25','A28':'A30','A29':'A30',
     'A32':'A37','A33':'A37','A34':'A37','A35':'A37','A36':'A37'}
m["group"] = m.code.map(G).fillna(m.code)

# how stats filled soil movement
def how(r):
    if pd.isna(r.SM_T): return ""
    if pd.notna(r.SM_S) and abs(r.SM_S - r.SM_T) <= max(0.02, 0.05 * r.SM_S): return "sheet SM"
    if (pd.notna(r.SS_S) and abs(r.SS_S - r.SM_T) <= 0.011) or (pd.notna(r.SS_R) and abs(r.SS_R - r.SM_T) <= 0.002):
        return "set = suspended load"
    if str(r.SM_S_raw).startswith("<"): return f'"{r.SM_S_raw}" -> {r.SM_T}'
    return "other"
m["stats_SM_source"] = m.apply(how, axis=1)

F = "Arial"
H = Font(name=F, bold=True, color="FFFFFF"); HF = PatternFill("solid", fgColor="305496")
B = Font(name=F); BB = Font(name=F, bold=True); T = Font(name=F, bold=True, size=13)
RED = PatternFill("solid", fgColor="F8CBAD"); YEL = PatternFill("solid", fgColor="FFF2CC"); GRY = PatternFill("solid", fgColor="EDEDED")
wrap = Alignment(wrap_text=True, vertical="top")

wb = Workbook()

def sheet(name, df, widths=None, nf=None, freeze="E2"):
    ws = wb.create_sheet(name)
    for j, c in enumerate(df.columns, 1):
        x = ws.cell(1, j, c); x.font = H; x.fill = HF; x.alignment = Alignment(wrap_text=True, vertical="center")
    for i, row in enumerate(df.itertuples(index=False), 2):
        for j, v in enumerate(row, 1):
            if isinstance(v, float) and np.isnan(v): v = None
            x = ws.cell(i, j, v); x.font = B
    ws.freeze_panes = freeze
    ws.auto_filter.ref = f"A1:{L(ws.max_column)}{ws.max_row}"
    ws.row_dimensions[1].height = 45
    for j, c in enumerate(df.columns, 1):
        ws.column_dimensions[L(j)].width = (widths or {}).get(c, 10)
    return ws

# ---------------- Event x bay
cols = ["code","date","group","bay","treat_S","treat_R","pairing","Q_S","Q_R","Q_T","SM_S","SM_S_raw","SM_R","SM_T",
        "stats_SM_source","C_S_gL","C_R_gL","SS_S","SS_R","rills_S","fans_S","flags","notes_S"]
d = m[cols].copy()
ws = sheet("Event_bay", d, {"pairing": 22, "treat_S": 11, "treat_R": 11, "stats_SM_source": 18, "flags": 34, "notes_S": 50,
                            "date": 11, "SM_S_raw": 8})
ci = {c: i + 1 for i, c in enumerate(cols)}
n = ws.max_row
# appended formula columns
extra = ["BL_S (SM_S-SS_S)", "BL_R (SM_R-SS_R)", "dQ S-R (mm)", "dSM S-R (t/ha)", "dSS S-R (t/ha)", "SS_S check Q_S*C_S/100", "SS_R check Q_R*C_R/100"]
base = ws.max_column
for k, h in enumerate(extra, 1):
    x = ws.cell(1, base + k, h); x.font = H; x.fill = HF; x.alignment = Alignment(wrap_text=True)
    ws.column_dimensions[L(base + k)].width = 11
c = lambda name, r: f"{L(ci[name])}{r}"
for r in range(2, n + 1):
    f = [f'=IF(OR({c("SM_S",r)}="",{c("SS_S",r)}=""),"",{c("SM_S",r)}-{c("SS_S",r)})',
         f'=IF(OR({c("SM_R",r)}="",{c("SS_R",r)}=""),"",{c("SM_R",r)}-{c("SS_R",r)})',
         f'=IF(OR({c("Q_S",r)}="",{c("Q_R",r)}=""),"",{c("Q_S",r)}-{c("Q_R",r)})',
         f'=IF(OR({c("SM_S",r)}="",{c("SM_R",r)}=""),"",{c("SM_S",r)}-{c("SM_R",r)})',
         f'=IF(OR({c("SS_S",r)}="",{c("SS_R",r)}=""),"",{c("SS_S",r)}-{c("SS_R",r)})',
         f'=IF(OR({c("Q_S",r)}="",{c("C_S_gL",r)}=""),"",{c("Q_S",r)}*{c("C_S_gL",r)}/100)',
         f'=IF(OR({c("Q_R",r)}="",{c("C_R_gL",r)}=""),"",{c("Q_R",r)}*{c("C_R_gL",r)}/100)']
    for k, fx in enumerate(f, 1):
        x = ws.cell(r, base + k, fx); x.font = B; x.number_format = "0.000"
    for name in ["Q_S","Q_R","Q_T","SM_S","SM_R","SM_T","C_S_gL","C_R_gL","SS_S","SS_R","rills_S","fans_S"]:
        ws.cell(r, ci[name]).number_format = "0.000"
    ws.cell(r, ci["date"]).number_format = "yyyy-mm-dd"
    for name in ["notes_S", "flags"]:
        ws.cell(r, ci[name]).alignment = Alignment(wrap_text=False)
rng = lambda col: f"{L(col)}2:{L(col)}{n}"
# highlight disagreements
ws.conditional_formatting.add(rng(base+3), FormulaRule(formula=[f'AND({L(base+3)}2<>"",ABS({L(base+3)}2)>MAX(0.02,0.05*ABS({c("Q_S",2)})))'], fill=RED))
ws.conditional_formatting.add(rng(base+4), FormulaRule(formula=[f'AND({L(base+4)}2<>"",ABS({L(base+4)}2)>MAX(0.05,0.05*ABS({c("SM_S",2)})))'], fill=RED))
ws.conditional_formatting.add(rng(base+5), FormulaRule(formula=[f'AND({L(base+5)}2<>"",ABS({L(base+5)}2)>MAX(0.02,0.1*ABS({c("SS_S",2)})))'], fill=RED))
for col in (base+1, base+2):
    ws.conditional_formatting.add(rng(col), FormulaRule(formula=[f'AND({L(col)}2<>"",{L(col)}2<-0.005)'], fill=YEL))
ws.conditional_formatting.add(rng(base+6), FormulaRule(formula=[f'AND({L(base+6)}2<>"",{c("SS_S",2)}<>"",ABS({L(base+6)}2-{c("SS_S",2)})>0.02+0.1*{c("SS_S",2)})'], fill=RED))
ws.conditional_formatting.add(rng(ci["stats_SM_source"]), FormulaRule(formula=[f'{c("stats_SM_source",2)}="set = suspended load"'], fill=YEL))
ws.conditional_formatting.add(rng(ci["SM_T"]), FormulaRule(formula=[f'AND({c("SM_T",2)}<>"",{c("SM_S",2)}<>"",ABS({c("SM_T",2)}-{c("SM_S",2)})>MAX(0.05,0.05*{c("SM_S",2)}))'], fill=RED))

# ---------------- Storm groups (formulas over Event_bay)
gk = m.groupby(["group","bay"]).agg(treat=("treat_S","last"), sheets=("code", lambda x: ", ".join(x)), n=("code","count")).reset_index()
gk["first_date"] = gk.group.map(m.groupby("group").date.min())
gk = gk.sort_values(["first_date","bay"])
wsg = wb.create_sheet("Storm_groups")
hdr = ["group","bay","treatment (summary sheet)","sheets in group","first date","Q_S","Q_R","SM_S","SM_R","SM_T","SS_S","SS_R",
       "BL_S","BL_R","bedload share S","bedload share R","SM_T - SM_S"]
for j, h in enumerate(hdr, 1):
    x = wsg.cell(1, j, h); x.font = H; x.fill = HF; x.alignment = Alignment(wrap_text=True, vertical="center")
EB = "Event_bay"
col = lambda name: f"{EB}!${L(ci[name])}$2:${L(ci[name])}${n}"
for i, g in enumerate(gk.itertuples(index=False), 2):
    vals = [g.group, g.bay, g.treat, g.sheets, g.first_date]
    for j, v in enumerate(vals, 1):
        wsg.cell(i, j, v).font = B
    for j, name in enumerate(["Q_S","Q_R","SM_S","SM_R","SM_T","SS_S","SS_R"], 6):
        x = wsg.cell(i, j, f'=SUMIFS({col(name)},{col("group")},$A{i},{col("bay")},$B{i})'); x.font = B; x.number_format = "0.000"
    for j, fx in enumerate([f"=H{i}-K{i}", f"=I{i}-L{i}",
                            f'=IF(H{i}>=0.5,MAX(0,1-K{i}/H{i}),"")', f'=IF(I{i}>=0.5,MAX(0,1-L{i}/I{i}),"")', f"=J{i}-H{i}"], 13):
        x = wsg.cell(i, j, fx); x.font = B; x.number_format = "0%" if j in (15, 16) else "0.000"
ng = wsg.max_row
wsg.freeze_panes = "F2"; wsg.auto_filter.ref = f"A1:Q{ng}"; wsg.row_dimensions[1].height = 45
for j, w in enumerate([7,5,14,22,11] + [9]*12, 1): wsg.column_dimensions[L(j)].width = w
for colx in ("M", "N"):
    wsg.conditional_formatting.add(f"{colx}2:{colx}{ng}", FormulaRule(formula=[f"{colx}2<-0.005"], fill=YEL))
wsg.conditional_formatting.add(f"Q2:Q{ng}", FormulaRule(formula=[f"ABS(Q2)>MAX(0.05,0.05*H2)"], fill=RED))

# ---------------- Events
e = ev.copy()
wse = sheet("Event_windows", e, {"review_window": 34, "code": 6, "date": 11}, freeze="C2")
for r in range(2, wse.max_row + 1): wse.cell(r, 2).number_format = "yyyy-mm-dd"
k = wse.max_column + 1
x = wse.cell(1, k, "rain R - S daily (mm)"); x.font = H; x.fill = HF; x.alignment = Alignment(wrap_text=True)
for r in range(2, wse.max_row + 1):
    wse.cell(r, k, f'=IF(OR(F{r}="",D{r}=""),"",F{r}-D{r})').number_format = "0.0"
wse.conditional_formatting.add(f"{L(k)}2:{L(k)}{wse.max_row}", FormulaRule(formula=[f'AND({L(k)}2<>"",ABS({L(k)}2)>2)'], fill=YEL))
wse.conditional_formatting.add(f"G2:G{wse.max_row}", FormulaRule(formula=["AND(G2<>\"\",G2>0.05)"], fill=RED))

# ---------------- Stats rows
st2 = st.drop(columns=["key_t","site"]).rename(columns={"match": "matched to (sheet, bay)"})
wss = sheet("Stats_rows", st2, {"matched to (sheet, bay)": 22, "treat_T": 11}, freeze="B2")
wss.conditional_formatting.add(f"F2:F{wss.max_row}", FormulaRule(formula=['LEFT(F2,2)="NO"'], fill=RED))

# ---------------- Summary
ws0 = wb.active; ws0.title = "Summary"
lines = [
 ("Greenwood event data: consistency of three sources", T),
 ("S = event summary sheets A1–A47 (per bay).  R = runoff/sediment data review (per fallow treatment; identical to Runoff_Soil_loss_Sediment_1979.sim minus summer crop).  T = event statistics summary, 'Load concentration' event list (Greenwood rows, undated).", B),
 ("", B),
 ("How the sources were lined up", BB),
 ("• R dates are the 9am reading, usually one day after the S date; multi-day storms are summed on S (e.g. A15 = R 7+8 Feb 1981; A38 = R 21–23 Jun 1983). Each S event was matched to the R day window that best reproduces its bay runoff — see Event_windows.", B),
 ("• Bays were paired with R treatments by name and by runoff; they agree wherever the sheet names a fallow treatment. Crop-phase sheets (Wheat, Stubble) were paired by runoff. The summer-crop bay is not in R.", B),
 ("• T rows were dated by matching treatment + runoff; 98 of 100 matched (Stats_rows).", B),
 ("", B),
 ("Findings", BB),
 ("1. Runoff: S and R agree to ±0.05 mm on all but 6 event-bays. Real differences: A11 Incorp (S 7.24, R 0 — but R records soil movement and conc, so R runoff is missing); A19 Zero-till (S 6.83, R 5.34); A47 Mulch (S 34.26, R 30.92 — R's 9 Apr 1984 mulch value is blank). T uses S runoff throughout.", B),
 ("2. Concentration: identical in S and R wherever both exist (S ppm = R g/L × 1000).", B),
 ("3. Suspended load, multi-day storms: S applies the event concentration to the whole event runoff; R puts load only on the day with a concentration and 0 on the other days. A15 Burnt: S 18.3 vs R 11.4 t/ha; A38: R is ~35–40% of S. Decide which convention the model calibration should use.", B),
 ("4. Suspended load, single errors on S (S ≠ its own Q×C): A5 Burnt 0.66 (calc 0.51), A8 Burnt 3.73 (2.07), A18 Burnt 0.21 (0.35), A35 Mulch 0.00 (0.026), A36 Sorghum 0.34 (0.034 — decimal slip), A47 Zero-till 0.17 (0.099). R is internally consistent.", B),
 ("5. Soil movement: S and R agree except (a) 'Negl' on S is 0.1 in R (≈15 bays) — the 0.1 is a nominal value, so R bedload on those events (~0.09) is spurious; (b) A12 (6 Dec 1980): S has Burnt 7.0 and Incorp 0.2 t/ha with conc, R has 0 — R books them to 10 Dec and 19 Dec 1980, days with no rain or runoff. A12's sediment should be moved back to 6–7 Dec in R/.sim.", B),
 ("6. Lumped storms ('#' on S): soil movement for A15–A16, A17–A18, A21–A22, A23–A25, A28–A30 and A32–A37 is recorded only on the summary sheet, while suspended load is per day. Per-day bedload is therefore negative or meaningless on those days; only group totals are valid (Storm_groups). The A37 note values (0.32, 0.12, 0.62, 0.34, 0.97) are the A32–A37 suspended totals per bay and match the summed daily loads.", B),
 ("7. T soil movement: 54 rows = S soil movement; 42 rows are set equal to suspended load (wherever S was '#', Negl, blank, and also A14 Burnt where S and R both say 2.0 t/ha); '<1' became 0.5. On lumped storms this double-counts: the summary event already holds the group's soil movement, and T adds the members' suspended load on top (A15 Burnt group: T 95.9 vs 93.3).", B),
 ("8. Bedload: over storm groups with ≥0.5 t/ha soil movement, bedload is ~80% of soil movement (median S 78%, R 83%; load-weighted S 79%). T's 'Sites' sheet gives a Greenwood median bedload share of 4% — an artefact of finding 7 (soil movement set to suspended load makes bedload zero). The 'Greenmount mostly bedload, Greenwood not' contrast does not hold.", B),
 ("9. T rain differs from S/R for some events (A19: T 44.2 mm vs S 17.5 / R 16.1); T uses storm totals where S has them. Two T rows are unmatched: Burnt 34.1 mm / 11.21 mm / 0.9 t/ha is A46 Burnt, where S and R give 9.0 t/ha (T took suspended 0.86); Sunflower 44.2 mm / 1.69 mm is the A19 Mulch bay mislabelled.", B),
 ("10. Rain: S daily vs R differs >2 mm on A6 (S 3.0, R 57.3 on 21 Jun 1979), A12 (two R days), A38 (R window includes 31.6 mm on 21 Jun). The storm total 26.8 mm on A2–A29 is a template carry-over in S.", B),
 ("", B),
 ("Sheets", BB),
 ("Event_bay — one row per sheet event × bay, all three sources side by side; formula columns for bedload and S−R differences. Red = sources disagree; yellow = negative bedload or T soil movement set to suspended load.", B),
 ("Storm_groups — totals over lumped storms (SUMIFS over Event_bay), bedload and bedload share.", B),
 ("Event_windows — which R days were matched to each S event, rain comparison and largest bay runoff mismatch.", B),
 ("Stats_rows — every Greenwood row in T and the sheet/bay it matched.", B),
]
for i, (t, f) in enumerate(lines, 1):
    x = ws0.cell(i, 1, t); x.font = f; x.alignment = wrap
ws0.column_dimensions["A"].width = 150
# key numbers table with formulas
r0 = len(lines) + 2
ws0.cell(r0, 1, "Key numbers (live from Storm_groups)").font = BB
tbl = [("Median bedload share, S (groups with SM ≥ 0.5 t/ha)", f"=MEDIAN(Storm_groups!O2:O{ng})"),
       ("Median bedload share, R", f"=MEDIAN(Storm_groups!P2:P{ng})"),
       ("Load-weighted bedload share, S", f'=1-SUMIFS(Storm_groups!K2:K{ng},Storm_groups!H2:H{ng},">=0.5")/SUMIFS(Storm_groups!H2:H{ng},Storm_groups!H2:H{ng},">=0.5")'),
       ("T reported Greenwood median bedload share (Sites sheet)", 0.0392),
       ("T rows with soil movement set to suspended load", f'=COUNTIF(Event_bay!{L(ci["stats_SM_source"])}2:{L(ci["stats_SM_source"])}{n},"set = suspended load")'),
       ("T rows matched", f'=COUNTA(Event_bay!{L(ci["Q_T"])}2:{L(ci["Q_T"])}{n})')]
for k, (lab, v) in enumerate(tbl, r0 + 1):
    ws0.cell(k, 1, lab).font = B
    x = ws0.cell(k, 2, v); x.font = BB; x.number_format = "0%" if "share" in lab else "0"
ws0.cell(r0 + 4, 3, "Source: event_statistics_summary.xlsx, Sites sheet").font = Font(name=F, italic=True, color="7F7F7F")
ws0.column_dimensions["B"].width = 10
wb.move_sheet("Summary", -wb.index(wb["Summary"]))
wb.save(out)
