"""
build_site_summary.py — simplified per-event summary workbook (layout of sample_summary.xlsx) for any site,
from the rules output (event_rules.py) and the extraction (event_sheets_extract.py).

Usage:
    python build_site_summary.py <site> <Site_events_authoritative.csv> <site_events_by_bay.csv> <site_events.csv> <out.xlsx>

Shaded cells differ from the original sheet; a comment gives the sheet entry and the rule applied.
"""
import sys
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter

FN = "AGaramond"
F = Font(name=FN, size=10); FB = Font(name=FN, size=10, bold=True); FT = Font(name=FN, size=12, bold=True)
ADJ = PatternFill("solid", fgColor="FFE699")
thin = Side(style="thin", color="BFBFBF")
TITLE = {"greenmount": "Greenmount", "wallumbilla": '"Fairlands" Wallumbilla', "greenwood": "Greenwood (Acland)"}
YEARS = {"greenmount": "1976-1991", "wallumbilla": "1983-1996", "greenwood": "1978-1984"}


def isnum(v):
    return isinstance(v, (int, float, np.integer, np.floating)) and not pd.isna(v)


def same(x, y):
    if not isnum(x) and not isnum(y):
        return True
    return isnum(x) and isnum(y) and abs(float(x) - float(y)) <= 1e-6


def sheet_txt(num, raw):
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return "blank" if not isnum(num) else f"{num:g}"


def mark(cell, text, shade=True):
    if shade:
        cell.fill = ADJ
    cell.comment = Comment(text, "check"); cell.comment.width, cell.comment.height = 280, 100


def pick(rules, keys):
    return "; ".join(p for p in str(rules).split("; ") if p and any(p.startswith(k) or k in p for k in keys)) or str(rules)


def main(site, auth_p, bay_p, ev_p, out_p):
    a = pd.read_csv(auth_p)
    s = pd.read_csv(bay_p)
    ev = pd.read_csv(ev_p).set_index("code")
    keep = ["code", "bay", "runoff_mm", "suspended_loss_t_ha", "total_soil_movement_t_ha", "peak_runoff_mm_hr",
            "time_of_rise_min", "microrelief", "sed_conc_ppm", "rills_t_ha", "fans_t_ha"] + [c for c in s.columns if c.endswith("_raw")]
    a = a.merge(s[[c for c in keep if c in s]], on=["code", "bay"], how="left", suffixes=("", "_x"))
    bays_all = sorted(a.bay.unique())
    cols = {b: get_column_letter(3 + k) for k, b in enumerate(bays_all)}
    last_col = get_column_letter(2 + len(bays_all))

    wb = Workbook()
    idx = wb.active; idx.title = "Index"
    idx["B1"] = f"Surface Management Trial_event summary sheets {TITLE[site]} {YEARS[site]}: agreed values"; idx["B1"].font = FT
    idx["B2"] = ("Values from the event summary sheets with the agreed rules. Shaded cells differ from the original "
                 "sheet; hover for the sheet entry and the rule.")
    idx["B2"].font = F
    for j, h in enumerate(["Event code", "Date", "Daily rain (mm)", "Combined event", "Adjusted cells", "Adjustments"], 2):
        idx.cell(4, j, h).font = FB
    idx.column_dimensions["A"].width = 1.2
    for col, w in zip("BCDEFG", [10, 11, 13, 14, 13, 110]):
        idx.column_dimensions[col].width = w

    order = list(dict.fromkeys(ev.index))
    for k, code in enumerate(order, 5):
        g = a[a.code == code].sort_values("bay")
        e = ev.loc[code]
        ws = wb.create_sheet(code)
        ws.sheet_view.showGridLines = False
        ws.column_dimensions["A"].width = 1.16; ws.column_dimensions["B"].width = 29
        for c in cols.values():
            ws.column_dimensions[c].width = 12.5

        def put(ref, v, f=F, nf=None, al=None):
            c = ws[ref]; c.value = v; c.font = f
            if nf: c.number_format = nf
            if al: c.alignment = Alignment(horizontal=al)
            return c
        put("B1", f"Surface Management Trial_event summary sheets {TITLE[site]} {YEARS[site]}", FB)
        put("B2", "Date:", FB, al="right")
        d = pd.to_datetime(e.date) if pd.notna(e.date) else None
        put("C2", d.to_pydatetime() if d is not None else e.get("date_raw"), FB, "dd-mm-yy", "center")
        put("D2", "Event code:", FB, al="right"); put("E2", code, FB, al="center")
        put("B6", "Rainfall", FB)
        for ref, t in [("B7", "Daily_ mm. {9am to 9am}"), ("B8", "Storm total_ mm."),
                       ("B9", "Rain in preceding   10 days (mm)"), ("B10", "Rainfall intensity I30  (mm/hr)")]:
            put(ref, t)
        put("C7", e.rain_daily_mm if isnum(e.rain_daily_mm) else None, nf="0.0")
        put("C8", e.rain_storm_mm if isnum(e.rain_storm_mm) else None, nf="0.0")
        p10 = e.get("rain_prev_10day_mm")
        put("C9", p10 if isnum(p10) else None, nf="0.0")
        put("C10", e.get("I30_mm_hr") if isnum(e.get("I30_mm_hr")) else None, nf="0.0")
        put("B13", "Conditions", FB)
        lab = {14: "Bay ", 15: "Treatment name", 16: "Cover (%)", 17: "MIcro-Relief (RMR)", 21: "Runoff (mm)",
               22: "Peak runoff rate (mm/hr)", 23: "Time of Rise", 26: "Rills (T/ha)", 27: "Fans (t/ha)",
               28: "Mean sediment conc (mg/L)", 29: "Suspended  loss (t/ha)", 30: "Total soil movement (T/ha)"}
        for r_, t in lab.items():
            put(f"B{r_}", t)
        put("B20", "Runoff", FB); put("B25", "Soil movement", FB)
        has_bl = site == "wallumbilla" and g.get("bedload_material_sheet", pd.Series(dtype=float)).notna().any()
        if has_bl:
            put("B31", "Bedload material (t/ha) (sheet)")
        adj = []
        for _, b in g.iterrows():
            c = cols[b.bay]
            put(f"{c}14", int(b.bay), al="center")
            put(f"{c}15", b.treatment_sheet if pd.notna(b.treatment_sheet) else None, al="center")  # names as on sheet
            put(f"{c}16", b.cover_pct if isnum(b.cover_pct) else None, nf="0", al="center")
            put(f"{c}17", b.microrelief if pd.notna(b.microrelief) else None, al="center")
            put(f"{c}21", b.runoff_mm if isnum(b.runoff_mm) else None, nf="0.00", al="center")
            put(f"{c}22", b.peak_runoff_mm_hr if isnum(b.peak_runoff_mm_hr) else None, nf="0.00", al="center")
            put(f"{c}23", b.time_of_rise_min if isnum(b.time_of_rise_min) else None, nf="0", al="center")
            put(f"{c}26", b.rills_t_ha if isnum(b.rills_t_ha) else None, nf="0.0#", al="center")
            put(f"{c}27", b.fans_t_ha if isnum(b.fans_t_ha) else None, nf="0.0#", al="center")
            put(f"{c}28", b.sed_conc_ppm if isnum(b.sed_conc_ppm) else None, nf="#,##0", al="center")
            put(f"{c}29", b.SS_final if isnum(b.SS_final) else None, nf="0.00#", al="center")
            put(f"{c}30", b.SM_final if isnum(b.SM_final) else None, nf="0.00#", al="center")
            if has_bl:
                put(f"{c}31", b.bedload_material_sheet if isnum(b.bedload_material_sheet) else None, nf="0.00#", al="center")
            rules = b.rule_applied if isinstance(b.rule_applied, str) else ""
            if not same(b.runoff_mm, b.runoff_mm_x):
                mark(ws[f"{c}21"], f"Sheet: {sheet_txt(b.runoff_mm_x, b.get('runoff_mm_raw'))}. Rule: {pick(rules, ['runoff'])}")
                adj.append(f"bay {b.bay} runoff")
            for row_, col_f, col_s, key, nm in [(28, "sed_conc_ppm", "sed_conc_ppm_x", "conc", "conc"),
                                                (29, "SS_final", "suspended_loss_t_ha", "SS", "suspended"),
                                                (30, "SM_final", "total_soil_movement_t_ha", "SM", "soil movement"),
                                                (26, "rills_t_ha", "rills_t_ha_x", "rills", "rills"), (27, "fans_t_ha", "fans_t_ha_x", "fans", "fans")]:
                rawc = {"conc": "sed_conc_ppm_raw", "SS": "suspended_loss_t_ha_raw", "SM": "total_soil_movement_t_ha_raw",
                        "rills": "rills_t_ha_raw", "fans": "fans_t_ha_raw"}[key]
                raw = b.get(rawc)
                sheetv = b.get(col_s) if col_s else (np.nan if isinstance(raw, str) else b[col_f])
                if isinstance(raw, str) or not same(b[col_f], sheetv):
                    if isinstance(raw, str) and isnum(b[col_f]) and key in ("rills", "fans", "conc") and not any(x in rules for x in (key,)):
                        continue
                    if not isinstance(raw, str) and same(b[col_f], sheetv):
                        continue
                    mark(ws[f"{c}{row_}"], f"Sheet: {sheet_txt(sheetv, raw)}. Rule: {pick(rules, [key, 'SM =', 'SM raised', 'combined', 'apportioned'] if key == 'SM' else [key])}")
                    adj.append(f"bay {b.bay} {nm}")
        r_ = 34
        put(f"B{r_-1}", "NOTES (from sheet):", FB)
        if isinstance(e.notes, str):
            for line in e.notes.split(" | "):
                put(f"B{r_}", line); r_ += 1
        put(f"B{r_+1}", "Adjustments:", FB)
        rr = r_ + 2
        uniq = list(dict.fromkeys(x for rl in g.rule_applied.dropna() for x in rl.split("; ") if x))
        for u in uniq or ["none"]:
            put(f"B{rr}", u); rr += 1
        put(f"B{rr+1}", "Shaded cells differ from the original sheet; hover for the sheet entry. Units: conc mg/L; loads t/ha.")
        for rrow in (14, 21, 30):
            for col in ["B"] + list(cols.values()):
                ws[f"{col}{rrow}"].border = Border(bottom=thin)
        grp = g.event_group.dropna()
        grp = grp[grp != ""].iloc[0] if (grp != "").any() else ""
        idx.cell(k, 2, code).hyperlink = f"#'{code}'!A1"
        idx.cell(k, 2).font = Font(name=FN, size=10, color="0563C1", underline="single")
        c3 = idx.cell(k, 3, d.to_pydatetime() if d is not None else None); c3.number_format = "dd-mm-yy"
        idx.cell(k, 4, e.rain_daily_mm if isnum(e.rain_daily_mm) else None).number_format = "0.0"
        idx.cell(k, 5, grp)
        adj = list(dict.fromkeys(adj))
        idx.cell(k, 6, len(adj)); idx.cell(k, 7, "; ".join(adj))
        for j in range(3, 8):
            idx.cell(k, j).font = F
        if adj:
            idx.cell(k, 6).fill = ADJ
    idx.freeze_panes = "B5"
    wb.save(out_p)


if __name__ == "__main__":
    main(*sys.argv[1:6])
