"""
build_event_summary.py — simplified per-event summary workbook (layout of sample_summary.xlsx) from the
authoritative Greenwood event table, for cross-checking against the original event summary sheets.

Usage:
    python build_event_summary.py <Greenwood_events_authoritative.csv> <events_by_bay.csv> <events.csv> <out.xlsx>

Cells whose value differs from the original sheet are shaded, with a comment giving the sheet value
and the rule applied.
"""
import sys
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment

FN = "AGaramond"
F = Font(name=FN, size=10); FB = Font(name=FN, size=10, bold=True); FT = Font(name=FN, size=12, bold=True)
ADJ = PatternFill("solid", fgColor="FFE699")
thin = Side(style="thin", color="BFBFBF")


def isnum(v):
    return isinstance(v, (int, float, np.integer, np.floating)) and not pd.isna(v)


def fmt_sheet(num, raw):
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return "blank" if not isnum(num) else f"{num:g}"


def main(auth_p, bay_p, ev_p, out_p):
    a = pd.read_csv(auth_p)
    s = pd.read_csv(bay_p)
    ev = pd.read_csv(ev_p).set_index("code")
    a = a.merge(s[["code", "bay", "peak_runoff_mm_hr", "time_of_rise_min", "microrelief",
                   "runoff_mm", "suspended_loss_t_ha", "total_soil_movement_t_ha", "rills_t_ha_raw", "fans_t_ha_raw"]
                  + [c for c in ["suspended_loss_t_ha_raw", "total_soil_movement_t_ha_raw", "time_of_rise_min_raw"] if c in s]],
                  on=["code", "bay"], how="left", suffixes=("", "_sheet"))
    wb = Workbook()
    idx = wb.active; idx.title = "Index"
    idx["B1"] = "Surface Management Trial_event summary sheets Greenwood (Acland) 1978-1984: agreed values"; idx["B1"].font = FT
    idx["B2"] = ("Values from the event summary sheets with the agreed rules (1 Dec 2026). Shaded cells differ from the "
                 "original sheet; hover for the sheet value and the rule.")
    idx["B2"].font = F
    for j, h in enumerate(["Event code", "Date", "Daily rain (mm)", "Adjusted cells", "Adjustments"], 2):
        c = idx.cell(4, j, h); c.font = FB
    idx.column_dimensions["A"].width = 1.2
    for col, w in zip("BCDEF", [10, 11, 13, 13, 110]):
        idx.column_dimensions[col].width = w

    codes = sorted(a.code.unique(), key=lambda c: int(c[1:]))
    for k, code in enumerate(codes, 5):
        g = a[a.code == code].sort_values("bay")
        e = ev.loc[code]
        ws = wb.create_sheet(code)
        ws.column_dimensions["A"].width = 1.16
        ws.column_dimensions["B"].width = 29
        for col in "CDEFG":
            ws.column_dimensions[col].width = 12.5
        ws.sheet_view.showGridLines = False
        put = lambda ref, v, f=F, nf=None, al=None: _put(ws, ref, v, f, nf, al)
        put("B1", "Surface Management Trial_event summary sheets Greenwood (Acland) 1978-1984", FB, al="left")
        put("B2", "Date:", FB, al="right"); put("C2", pd.Timestamp(g.date.iloc[0]).to_pydatetime(), FB, "dd-mm-yy", "center")
        put("D2", "Event code:", FB, al="right"); put("E2", code, FB, al="center")
        put("B6", "Rainfall", FB)
        labels = [("B7", "Daily_ mm. {9am to 9am}"), ("B8", "Storm total_ mm."),
                  ("B9", "Rain in preceding   10 days (mm)"), ("B10", "Rainfall intensity I30  (mm/hr)")]
        for ref, t in labels:
            put(ref, t)
        rain = g.rain_daily_mm.iloc[0]
        put("C7", rain, nf="0.0")
        put("C8", e.rain_storm_mm if isnum(e.rain_storm_mm) else None, nf="0.0")
        put("C9", e.get("rain_prev_10day_mm") if isnum(e.get("rain_prev_10day_mm")) else None, nf="0.0")
        put("C10", e.get("I30_mm_hr") if isnum(e.get("I30_mm_hr")) else None, nf="0.0")
        adj = []
        if code == "A6":
            mark(ws["C7"], "Sheet: 3.0 mm. Rule: rain 57.3 mm as in climate file (21 Jun 1979)."); adj.append("Rain 3.0 -> 57.3 mm")
        if not isnum(e.rain_storm_mm) and isinstance(e.get("rain_storm_flag"), str):
            ws["C8"].comment = Comment("Sheet shows 26.8 mm, a template carry-over; left blank.", "check")
        put("B13", "Conditions", FB)
        rowsmap = {"bay": 14, "treatment": 15, "cover": 16, "rmr": 17, "runoff": 21, "peak": 22, "rise": 23,
                   "rills": 26, "fans": 27, "conc": 28, "ss": 29, "sm": 30}
        put("B14", "Bay "); put("B15", "Treatment name"); put("B16", "Cover (%)"); put("B17", "MIcro-Relief (RMR)")
        put("B20", "Runoff", FB); put("B21", "Runoff (mm)"); put("B22", "Peak runoff rate (mm/hr)"); put("B23", "Time of Rise")
        put("B25", "Soil movement", FB); put("B26", "Rills (T/ha)"); put("B27", "Fans (t/ha)")
        put("B28", "Mean sediment conc (mg/L)"); put("B29", "Suspended  loss (t/ha)"); put("B30", "Total soil movement (T/ha)")
        for _, b in g.iterrows():
            col = "CDEFG"[int(b.bay) - 1]
            cell = lambda key: ws[f"{col}{rowsmap[key]}"]
            put(f"{col}14", int(b.bay), al="center")
            put(f"{col}15", b.treatment, al="center")
            if b.treatment != b.treatment_sheet:
                mark(cell("treatment"), f"Sheet: {b.treatment_sheet}. Rule: sorghum/sunflower = Summer crop.", shade=False)
            put(f"{col}16", b.cover_pct if isnum(b.cover_pct) else None, nf="0", al="center")
            put(f"{col}17", b.microrelief if pd.notna(b.microrelief) else None, al="center")
            put(f"{col}21", b.runoff_mm if isnum(b.runoff_mm) else None, nf="0.00", al="center")
            put(f"{col}22", b.peak_runoff_mm_hr if isnum(b.peak_runoff_mm_hr) else None, nf="0.00", al="center")
            put(f"{col}23", b.time_of_rise_min if isnum(b.time_of_rise_min) else None, nf="0", al="center")
            put(f"{col}26", b.rills_t_ha if isnum(b.rills_t_ha) else (b.rills_t_ha_raw if pd.notna(b.rills_t_ha_raw) else None), nf="0.0#", al="center")
            put(f"{col}27", b.fans_t_ha if isnum(b.fans_t_ha) else (b.fans_t_ha_raw if pd.notna(b.fans_t_ha_raw) else None), nf="0.0#", al="center")
            put(f"{col}28", round(b.sed_conc_g_L * 1000) if isnum(b.sed_conc_g_L) else None, nf="#,##0", al="center")
            put(f"{col}29", b.SS_final if isnum(b.SS_final) else None, nf="0.00#", al="center")
            put(f"{col}30", b.SM_final if isnum(b.SM_final) else None, nf="0.00#", al="center")
            rules = str(b.rule_applied) if pd.notna(b.rule_applied) else ""
            # runoff
            if not same(b.runoff_mm, b.runoff_mm_sheet):
                mark(cell("runoff"), f"Sheet: {fmt_sheet(b.runoff_mm_sheet, b.runoff_raw)}. Rule: {pick(rules, 'runoff')}")
                adj.append(f"bay {int(b.bay)} runoff")
            if not same(b.SS_final, b.suspended_loss_t_ha):
                mark(cell("ss"), f"Sheet: {fmt_sheet(b.suspended_loss_t_ha, b.get('suspended_loss_t_ha_raw'))}. Rule: {pick(rules, 'SS')}")
                adj.append(f"bay {int(b.bay)} suspended")
            if not same(b.SM_final, b.total_soil_movement_t_ha):
                mark(cell("sm"), f"Sheet: {fmt_sheet(b.total_soil_movement_t_ha, b.get('total_soil_movement_t_ha_raw'))}. Rule: {pick(rules, 'SM') or rules}")
                adj.append(f"bay {int(b.bay)} soil movement")
            if "N.D" in rules:
                mark(cell("sm"), "Sheet: N.D. Not determined; left blank.")
        # notes
        put("B33", "NOTES (from sheet):", FB)
        notes = g.notes.iloc[0]
        r = 34
        if isinstance(notes, str):
            for line in notes.split(" | "):
                put(f"B{r}", line); r += 1
        put(f"B{r+1}", "Adjustments:", FB)
        rr = r + 2
        uniq = sorted(set(x for rl in g.rule_applied.dropna() for x in rl.split("; ")))
        if code == "A6":
            uniq = [u for u in uniq if not u.startswith("A6 rain")] + ["Rain 3.0 -> 57.3 mm (climate file)"]
        for u in uniq or ["none"]:
            put(f"B{rr}", u); rr += 1
        put(f"B{rr+1}", "Shaded cells differ from the original sheet; hover for the sheet value. "
                        "Units: Sed conc mg/L; loads t/ha.")
        for rrow in (14, 21, 30):
            for col in "BCDEFG":
                ws[f"{col}{rrow}"].border = Border(bottom=thin)
        # index row
        idx.cell(k, 2, code).hyperlink = f"#'{code}'!A1"
        idx.cell(k, 2).font = Font(name=FN, size=10, color="0563C1", underline="single")
        idx.cell(k, 3, pd.Timestamp(g.date.iloc[0]).to_pydatetime()).number_format = "dd-mm-yy"
        idx.cell(k, 4, rain).number_format = "0.0"
        idx.cell(k, 5, len(adj))
        idx.cell(k, 6, "; ".join(adj))
        for j in range(3, 7):
            idx.cell(k, j).font = F
        if adj:
            idx.cell(k, 5).fill = ADJ
    idx.freeze_panes = "B5"
    wb.save(out_p)


def _put(ws, ref, v, f, nf, al):
    c = ws[ref]; c.value = v; c.font = f
    if nf: c.number_format = nf
    if al: c.alignment = Alignment(horizontal=al)


def mark(cell, text, shade=True):
    if shade:
        cell.fill = ADJ
    cell.comment = Comment(text, "check")
    cell.comment.width, cell.comment.height = 260, 90


def same(x, y):
    if not isnum(x) and not isnum(y):
        return True
    if isnum(x) and isnum(y):
        return abs(float(x) - float(y)) <= 1e-6
    return False


def pick(rules, kind):
    parts = [p for p in rules.split("; ") if p]
    if kind == "runoff":
        sel = [p for p in parts if "runoff T.F" in p]
    elif kind == "SS":
        sel = [p for p in parts if p.startswith("SS")]
    else:
        sel = [p for p in parts if p.startswith("SM") or "split" in p or "apportioned" in p or "A14" in p or "raised" in p]
    return "; ".join(sel)


if __name__ == "__main__":
    main(*sys.argv[1:5])
