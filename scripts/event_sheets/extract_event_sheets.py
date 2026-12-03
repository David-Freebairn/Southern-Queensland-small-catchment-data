"""
extract_event_sheets.py — pull every value from the Greenwood (Acland) event summary sheets
(one tab per event, A1..A47) into tidy CSV tables.

Usage:
    python extract_event_sheets.py "Greenwood_Event_summary_sheets_A1-A47_.xlsx" [out_dir]

Outputs:
    events_by_bay.csv  one row per event x bay: event-level rain data repeated on each row,
                       then bay-level management, runoff and sediment values
    events.csv         one row per event: rain data + notes
    extract_qa.txt     non-numeric entries kept as text (NEGL, N.D, etc) and other oddities
Rows are found by their label in column B, so a shifted row cannot misplace values.
"""
import re, sys, pathlib, datetime as dt
import openpyxl
import pandas as pd

BAYS = 5
FIRST_BAY_COL = 4  # column D

# label in column B (startswith, case-insensitive) -> output name, for per-bay rows
BAY_ROWS = [
    ("area", "area_ha"),
    ("treatment", "treatment"),
    ("cover", "cover_pct"),
    ("date last cultivated", "date_last_cultivated"),
    ("implement used", "implement"),
    ("micro-relief", "microrelief"),
    ("duration", "runoff_duration_min"),
    ("peak runoff rate", "peak_runoff_mm_hr"),
    ("time of rise", "time_of_rise_min"),
    ("rain until runoff", "rain_until_runoff_mm"),
    ("curve number", "curve_number"),
    ("rills", "rills_t_ha"),
    ("fans", "fans_t_ha"),
    ("mean sediment conc", "sed_conc_ppm"),
    ("suspended", "suspended_loss_t_ha"),
    ("total soil movement", "total_soil_movement_t_ha"),
]
TEXT_FIELDS = {"treatment", "implement", "microrelief", "date_last_cultivated"}
NONNUM_CODES = {"NEGL": 0.0, "NIL": 0.0}  # numeric value used; original kept in *_raw


def num(v):
    """Return (number or None, raw text if not cleanly numeric)."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None, None
    if isinstance(v, (int, float)):
        return float(v), None
    s = str(v).strip()
    if s.upper() in NONNUM_CODES:
        return NONNUM_CODES[s.upper()], s
    m = re.fullmatch(r"([-+]?(?:\d+\.?\d*|\.\d+))\s*(mm|%)?", s)
    if m:
        return float(m.group(1)), None
    return None, s


def find_row(ws, label, after=0):
    for r in range(after + 1, ws.max_row + 1):
        b = ws.cell(r, 2).value
        if isinstance(b, str) and b.strip().lower().startswith(label):
            return r
    return None


def extract(path, out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.load_workbook(path, data_only=True)
    sheets = [n for n in wb.sheetnames if re.fullmatch(r"A\d+", n.strip())]
    sheets.sort(key=lambda n: int(n.strip()[1:]))
    qa, ev_rows, bay_rows = [], [], []

    def note(sheet, field, raw):
        qa.append(f"{sheet}\t{field}\t{raw!r}")

    for n in sheets:
        ws = wb[n]
        cell = lambda r, c: ws.cell(r, c).value if r else None
        e = {"code": n.strip()}

        # date
        rd = next((c for row in ws.iter_rows() for c in row if c.value == "Date:"), None)
        d = ws.cell(rd.row, rd.column + 1).value if rd else None
        if isinstance(d, str):
            try:
                d = pd.to_datetime(d, dayfirst=True)
            except Exception:
                note(n, "date", d); d = None
        e["date"] = d.date() if isinstance(d, (dt.datetime, pd.Timestamp)) else d
        code = ws.cell(rd.row, rd.column + 3).value if rd else None
        if code and str(code).strip() != n.strip():
            note(n, "code on sheet differs from tab name", code)

        # rainfall block (values in column D unless stated)
        for lab, name in [("daily", "rain_daily_mm"), ("storm total", "rain_storm_mm")]:
            v, raw = num(cell(find_row(ws, lab), 4)); e[name] = v
            if raw: note(n, name, raw)
        r = find_row(ws, "rain in preceding")
        for c_lab, c_val in [(3, 4), (5, 6), (7, 8)]:
            lab = str(cell(r, c_lab) or "").replace(" ", "")
            v, raw = num(cell(r, c_val))
            e[f"rain_prev_{lab or c_lab}_mm"] = v
            if raw: note(n, f"rain_prev_{lab}", raw)
        r = find_row(ws, "ei30")
        v, raw = num(cell(r, 3) if cell(r, 3) is not None else cell(r, 4)); e["EI30"] = v
        if raw: note(n, "EI30", raw); e["EI30_raw"] = raw
        r = find_row(ws, "intensity")
        for rr in (r, r + 1 if r else None):
            for c in (3, 5, 7):
                lab = cell(rr, c)
                if isinstance(lab, str) and re.fullmatch(r"I\d+", lab.strip()):
                    v, raw = num(cell(rr, c + 1)); e[f"{lab.strip()}_mm_hr"] = v
                    if raw: note(n, lab, raw)
        hy = cell(find_row(ws, "hydsys"), 4); e["hydsys_code"] = hy

        # notes: between NOTES: and Microrelief Indicator
        rn, rm = find_row(ws, "notes"), find_row(ws, "microrelief indicator")
        lines = []
        if rn:
            for rr in range(rn, (rm or ws.max_row + 1)):
                for c in range(2, 12):
                    v = cell(rr, c)
                    if isinstance(v, str) and v.strip() and v.strip() != "NOTES:":
                        lines.append(v.strip())
                    elif isinstance(v, (dt.datetime, int, float)) and rr > rn:
                        lines.append(str(v))
            # NOTES: cell itself may hold text after the label
            first = str(cell(rn, 2)).strip()
            if first not in ("NOTES:",) and first.lower().startswith("notes"):
                lines.insert(0, first[6:].strip())
        e["notes"] = " | ".join(lines)
        ev_rows.append(e)

        # per-bay rows
        rows = {name: find_row(ws, lab) for lab, name in BAY_ROWS}
        r_mm = None
        rr = find_row(ws, "runoff")
        while rr:
            if str(cell(rr, 3) or "").strip() == "(mm)":
                r_mm = rr; break
            rr = find_row(ws, "runoff", rr)
        rows["runoff_mm"] = r_mm
        rows["runoff_pct"] = r_mm + 1 if r_mm and str(cell(r_mm + 1, 3) or "").strip() == "(%)" else None
        bay_r = find_row(ws, "bay")
        for i in range(BAYS):
            col = FIRST_BAY_COL + i
            b = {"code": e["code"], "date": e["date"], "bay": cell(bay_r, col) or i + 1}
            for name, r in rows.items():
                v = cell(r, col)
                if name in TEXT_FIELDS:
                    if isinstance(v, dt.datetime):
                        v = v.date()
                    elif isinstance(v, str):
                        v = v.strip() or None
                    b[name] = v
                else:
                    x, raw = num(v); b[name] = x
                    if raw:
                        b[name + "_raw"] = raw; note(f"{n} bay{i+1}", name, raw)
            bay_rows.append(b)

    ev = pd.DataFrame(ev_rows)
    # Storm total of 26.8 mm is copied on every sheet A1-A29 (template carry-over in the
    # source workbook). Keep A1 (its own value), blank A2-A29 and record why.
    num_code = ev.code.str[1:].astype(int)
    stale = (ev.rain_storm_mm == 26.8) & (num_code.between(2, 29))
    ev["rain_storm_flag"] = ""
    ev.loc[stale, "rain_storm_flag"] = "26.8 copied from template in source; blanked"
    ev.loc[stale, "rain_storm_mm"] = None
    bay = pd.DataFrame(bay_rows)
    # drop bay rows that are completely empty (bay not in use)
    vals = [c for c in bay.columns if c not in ("code", "date", "bay", "area_ha")]
    empty = bay[vals].isna().all(axis=1)
    bay = bay[~empty]
    # put _raw columns next to their numeric column
    order = []
    for c in bay.columns:
        if not c.endswith("_raw"):
            order.append(c)
            if c + "_raw" in bay.columns:
                order.append(c + "_raw")
    bay = bay[order]
    full = bay.merge(ev, on=["code", "date"], how="left")
    want = ["code", "date", "bay", "treatment", "area_ha",
            "rain_daily_mm", "rain_storm_mm", "rain_storm_flag", "rain_prev_1day_mm", "rain_prev_5day_mm",
            "rain_prev_10day_mm", "EI30", "EI30_raw", "I5_mm_hr", "I6_mm_hr", "I10_mm_hr", "I12_mm_hr",
            "I15_mm_hr", "I30_mm_hr", "I60_mm_hr",
            "cover_pct", "date_last_cultivated", "implement", "microrelief",
            "runoff_mm", "runoff_mm_raw", "runoff_pct", "runoff_duration_min", "runoff_duration_min_raw",
            "peak_runoff_mm_hr", "time_of_rise_min", "time_of_rise_min_raw", "rain_until_runoff_mm",
            "rain_until_runoff_mm_raw", "curve_number",
            "rills_t_ha", "rills_t_ha_raw", "fans_t_ha", "fans_t_ha_raw", "sed_conc_ppm", "sed_conc_ppm_raw",
            "suspended_loss_t_ha", "suspended_loss_t_ha_raw", "total_soil_movement_t_ha",
            "total_soil_movement_t_ha_raw", "hydsys_code", "notes"]
    cols = [c for c in want if c in full.columns]
    full = full[cols + [c for c in full.columns if c not in cols]]

    full.to_csv(out / "events_by_bay.csv", index=False)
    ev.to_csv(out / "events.csv", index=False)

    # QA summary
    rep = [f"{len(sheets)} event sheets read: {sheets[0]}..{sheets[-1]}",
           f"{len(full)} event x bay rows ({int(empty.sum())} empty bay columns dropped)", ""]
    dups = ev[ev.date.duplicated(keep=False)]
    if len(dups):
        rep.append("Events sharing a date: " + ", ".join(f"{c} {d}" for c, d in dups[["code", "date"]].values))
    s = pd.Series([pd.Timestamp(x) for x in ev.date])
    back = ev.code[(s.diff().dt.days < 0).values].tolist()
    if back:
        rep.append("Event dates out of order at: " + ", ".join(back))
    if stale.any():
        rep.append(f"Storm total 26.8 mm repeated on {', '.join(ev.code[stale])}: blanked (see rain_storm_flag)")
    bad = full[(full.runoff_mm > full.rain_daily_mm)]
    if len(bad):
        rep.append("Runoff > daily rain: " + ", ".join(f"{c} bay{b}" for c, b in bad[["code", "bay"]].values))
    chk = full.dropna(subset=["runoff_mm", "runoff_pct", "rain_daily_mm"])
    chk = chk[(chk.rain_daily_mm > 0)]
    off = chk[(100 * chk.runoff_mm / chk.rain_daily_mm - chk.runoff_pct).abs() > 1.5]
    if len(off):
        rep.append("Runoff % on sheet != runoff/daily rain (>1.5 pts): " +
                   ", ".join(f"{c} bay{b}" for c, b in off[["code", "bay"]].values))
    sm = full.dropna(subset=["suspended_loss_t_ha", "total_soil_movement_t_ha"])
    sm = sm[sm.suspended_loss_t_ha > sm.total_soil_movement_t_ha + 1e-6]
    if len(sm):
        rep.append("Suspended loss > total soil movement: " +
                   ", ".join(f"{c} bay{b}" for c, b in sm[["code", "bay"]].values))
    ss = full.dropna(subset=["runoff_mm", "sed_conc_ppm", "suspended_loss_t_ha"])
    ss = ss[(ss.runoff_mm > 0) & (ss.sed_conc_ppm > 0)]
    calc = ss.runoff_mm * ss.sed_conc_ppm / 1e5  # mm x mg/L -> t/ha
    off = ss[(calc - ss.suspended_loss_t_ha).abs() > 0.02 + 0.1 * ss.suspended_loss_t_ha]
    if len(off):
        rep.append("Suspended loss != runoff x conc (>10%): " +
                   ", ".join(f"{c} bay{b} ({cl:.3g} vs {v})" for (c, b, v), cl in
                             zip(off[["code", "bay", "suspended_loss_t_ha"]].values, calc[off.index])))
    rep += ["", "Non-numeric entries (numeric column left blank, or NEGL -> 0; text kept in *_raw):",
            "sheet\tfield\tvalue"] + qa
    (out / "extract_qa.txt").write_text("\n".join(rep))
    print("\n".join(rep[:12]))
    return full, ev


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "Greenwood_Event_summary_sheets_A1-A47_.xlsx"
    extract(src, sys.argv[2] if len(sys.argv) > 2 else pathlib.Path(src).resolve().parent / "event_output")
