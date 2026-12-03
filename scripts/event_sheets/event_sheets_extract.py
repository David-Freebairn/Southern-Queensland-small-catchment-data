"""
event_sheets_extract.py — extract the Surface Management Trial event summary sheets (Greenwood A*, Greenmount G*,
Wallumbilla R*) into tidy tables. Everything is located by its label, so layout differences between sites
(bay columns, date formats, extra rows) are handled.

Usage:
    python event_sheets_extract.py <workbook.xlsx> <site> <out_dir>

Outputs: <site>_events_by_bay.csv, <site>_events.csv, <site>_extract_qa.txt
"""
import re, sys, pathlib, datetime as dt
import openpyxl
import pandas as pd

BAY_ROWS = [  # label in column B (startswith, lower case) -> name
    ("area", "area_ha"), ("treatment", "treatment"), ("cover", "cover_pct"),
    ("date last cultivated", "date_last_cultivated"), ("days since cultivation", "days_since_cultivation"),
    ("rain since cultivation", "rain_since_cultivation_mm"), ("implement used", "implement"),
    ("micro-relief", "microrelief"), ("duration", "runoff_duration_min"), ("peak runoff rate", "peak_runoff_mm_hr"),
    ("time of rise", "time_of_rise_min"), ("rain until runoff", "rain_until_runoff_mm"), ("curve number", "curve_number"),
    ("rills", "rills_t_ha"), ("fans", "fans_t_ha"), ("mean sediment conc", "sed_conc_ppm"),
    ("suspended", "suspended_loss_t_ha"), ("bedload material", "bedload_material_t_ha"),
    ("total soil movement", "total_soil_movement_t_ha"),
]
TEXT = {"treatment", "implement", "microrelief", "date_last_cultivated"}
CODES0 = {"NEGL": None, "NIL": 0.0}


def num(v):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None, None
    if isinstance(v, bool):
        return None, str(v)
    if isinstance(v, (int, float)):
        return float(v), None
    s = str(v).strip()
    if s.upper().rstrip(".") in ("NIL",):
        return 0.0, s
    m = re.fullmatch(r"([-+]?(?:\d+\.?\d*|\.\d+))\s*(mm|%|mm/hr)?", s)
    if m:
        return float(m.group(1)), None
    return None, s


def parse_date(v):
    if isinstance(v, (dt.datetime, dt.date)):
        return pd.Timestamp(v).date(), None
    if v is None:
        return None, "no date"
    s = str(v).strip().replace(" ", "")
    m = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})", s)
    if m:
        d, mo, y = map(int, m.groups())
        y = y + 1900 if y < 100 else y
        try:
            return dt.date(y, mo, d), None
        except ValueError:
            return None, f"bad date {v!r}"
    return None, f"unparsed date {v!r}"


def label_rows(ws):
    out = []
    for r in range(1, ws.max_row + 1):
        b = ws.cell(r, 2).value
        if isinstance(b, str) and b.strip():
            out.append((r, b.strip().lower()))
    return out


def find(rows, label, after=0):
    for r, t in rows:
        if r > after and t.startswith(label):
            return r
    return None


def extract(path, site, out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.load_workbook(path, data_only=True)
    pat = {"greenwood": r"A\d+", "greenmount": r"G\d+[AB]?", "wallumbilla": r"R\s*\d+"}[site]
    sheets = [n for n in wb.sheetnames if re.fullmatch(pat, n.strip())]
    qa, evs, bays = [], [], []
    note = lambda *a: qa.append("\t".join(str(x) for x in a))
    for n in sheets:
        ws = wb[n]
        code = re.sub(r"\s+", "", n)
        rows = label_rows(ws)
        cell = lambda r, c: ws.cell(r, c).value if r else None
        e = {"code": code}
        # date and code on sheet
        dcell = next((c for row in ws.iter_rows(max_row=6) for c in row if isinstance(c.value, str) and c.value.strip() == "Date:"), None)
        draw = None
        if dcell:
            for k in range(1, 4):  # date may sit one or two cells to the right
                v = ws.cell(dcell.row, dcell.column + k).value
                if v is not None and not (isinstance(v, str) and not v.strip()):
                    draw = v; break
        e["date"], why = parse_date(draw)
        e["date_raw"] = draw if not isinstance(draw, dt.datetime) else None
        if why:
            note(code, "date", why)
        ccell = next((c for row in ws.iter_rows(max_row=6) for c in row if isinstance(c.value, str) and c.value.strip() == "Code:"), None)
        if ccell:
            cv = next((str(ws.cell(ccell.row, ccell.column + k).value).replace(" ", "") for k in range(1, 4)
                       if ws.cell(ccell.row, ccell.column + k).value is not None), "")
            if cv and cv != code:
                note(code, "code on sheet", cv)
        # rainfall
        for lab, name in [("daily", "rain_daily_mm"), ("storm total", "rain_storm_mm")]:
            r = find(rows, lab)
            vals = [cell(r, c) for c in range(3, 6)]
            v = next((x for x in vals if x is not None and not (isinstance(x, str) and x.strip() in ("mm", ""))), None)
            e[name], raw = num(v)
            if raw:
                note(code, name, raw); e[name + "_raw"] = raw
        r = find(rows, "rain in preceding")
        if r:
            for c in range(3, 12):
                lab = cell(r, c)
                if isinstance(lab, str) and re.fullmatch(r"\d+\s*day", lab.strip()):
                    nxt = cell(r, c + 1)
                    if isinstance(nxt, str) and re.fullmatch(r"\d+\s*day", nxt.strip()):
                        nxt = None
                    v, raw = num(nxt)
                    k = lab.replace(" ", "")
                    e[f"rain_prev_{k}_mm"] = v
                    if raw:
                        note(code, f"rain_prev_{k}", raw)
        r = find(rows, "ei30")
        v = cell(r, 3) if cell(r, 3) is not None else cell(r, 4)
        e["EI30"], raw = num(v)
        if raw:
            note(code, "EI30", raw)
        r = find(rows, "intensity")
        for rr in (r, r + 1 if r else None):
            for c in range(3, 12):
                lab = cell(rr, c)
                if isinstance(lab, str) and re.fullmatch(r"I\d+", lab.strip()):
                    v, raw = num(cell(rr, c + 1))
                    e[f"{lab.strip()}_mm_hr"] = v
                    if raw:
                        note(code, lab, raw)
        # notes
        rn = find(rows, "notes")
        lines = []
        if rn:
            for rr in range(rn, ws.max_row + 1):
                for c in range(2, 12):
                    v = cell(rr, c)
                    if v is None:
                        continue
                    t = v.strftime("%d/%m/%Y") if isinstance(v, dt.datetime) else str(v).strip()
                    if t and t not in ("NOTES:",) and not t.lower().startswith("compiled"):
                        lines.append(t.replace("NOTES:", "").strip())
        e["notes"] = " | ".join(l for l in lines if l)
        evs.append(e)

        # bays
        rb = find(rows, "bay")
        bay_cols = [c for c in range(3, 12) if isinstance(cell(rb, c), (int, float)) and not isinstance(cell(rb, c), bool)]
        rmap = {}
        for lab, name in BAY_ROWS:
            rmap[name] = find(rows, lab)
        # runoff mm / % rows: first 'runoff' row with '(mm)' in C
        rr = None
        for r, t in rows:
            if t.startswith("runoff") and str(cell(r, 3) or "").strip() == "(mm)":
                rr = r; break
        rmap["runoff_mm"] = rr
        rmap["runoff_pct"] = rr + 1 if rr and str(cell(rr + 1, 3) or "").strip() == "(%)" else None
        tsm = [r for r, t in rows if t.startswith("total soil movement")]
        if len(tsm) > 1:
            note(code, "layout", f"{len(tsm)} 'Total soil movement' rows {tsm}; first used")
        for c in bay_cols:
            b = {"code": code, "date": e["date"], "bay": int(cell(rb, c))}
            for name, r in rmap.items():
                v = cell(r, c)
                if name in TEXT:
                    if isinstance(v, dt.datetime):
                        v = v.date()
                    elif isinstance(v, str):
                        v = v.strip() or None
                    b[name] = v
                else:
                    x, raw = num(v)
                    b[name] = x
                    if raw:
                        b[name + "_raw"] = raw
                        note(f"{code} bay{b['bay']}", name, raw)
            bays.append(b)
    ev = pd.DataFrame(evs)
    bay = pd.DataFrame(bays)
    vals = [c for c in bay.columns if c not in ("code", "date", "bay", "area_ha")]
    bay = bay[~bay[vals].isna().all(axis=1)]
    order = []
    for c in bay.columns:
        if not c.endswith("_raw"):
            order.append(c)
            if c + "_raw" in bay.columns:
                order.append(c + "_raw")
    bay = bay[order]
    bay.to_csv(out / f"{site}_events_by_bay.csv", index=False)
    ev.to_csv(out / f"{site}_events.csv", index=False)
    (out / f"{site}_extract_qa.txt").write_text("sheet\tfield\tvalue\n" + "\n".join(qa))
    return ev, bay, qa


if __name__ == "__main__":
    ev, bay, qa = extract(sys.argv[1], sys.argv[2], sys.argv[3])
    print(len(ev), "events,", len(bay), "event x bay rows,", len(qa), "QA notes")
