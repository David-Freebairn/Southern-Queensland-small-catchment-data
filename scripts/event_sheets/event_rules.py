"""
event_rules.py — apply the agreed event-data rules (David, 1 Dec 2026) to an extracted event table
(event_sheets_extract.py output) for any site, and record what was done to each value.

Usage:
    python event_rules.py <site> <site>_events_by_bay.csv <site>_events.csv <out.csv> [<site>_compare.csv]

Rules
  * The event summary sheets are the authority.
  * Negligible: soil movement 0.1 t/ha, suspended load 0.01 t/ha ('negl', 'neg', 'negl 0.01', 'negl (0.)' ...).
  * Total soil movement = max(book value, suspended load TSS). No book value ('See Gxx', '#', '<1', blank) -> TSS.
  * Trickle flow (T.F., TF, '0.1 Trickle') -> 0.1 mm runoff. 'Nil' -> 0. N.D / nd = not determined (blank).
  * Suspended loss blank with runoff and concentration -> runoff x conc / 100 000 (ppm).
  * Numbers carrying a marker are kept and flagged: '5 ***' (estimate), '4.6?' (uncertain), '4.38A' (footnote),
    '#1532', 'Weir (10mm)' (weir estimate), '~1'. Ranges ('5 to 7', '2 to 5') -> midpoint, flagged.
  * Sorghum, sunflower, maize -> 'Summer crop'; spelling variants harmonised; sheet name kept.
  * Combined events: GROUPS below. 'as_sheet' = summary sheet keeps the group total, member days take TSS;
    'apportion' = summary-sheet total split across the group's events by each bay's runoff (then max with TSS).
"""
import re, sys
import numpy as np, pandas as pd

NEGL_SM, NEGL_SS, TF = 0.1, 0.01, 0.1

# combined events per site: summary sheet -> (member events incl. summary, method)
GROUPS = {  # summary sheet -> (member events incl. summary, method, bays or None for all)
    "greenmount": {
        "G39": (["G38", "G39"], "apportion", None),            # G39 includes previous day's soil movement
        "G43": (["G40", "G41", "G42", "G43"], "apportion", None),  # G43 = rest of 1-10 Mar 1982
        "G68": (["G67", "G68"], "apportion", [1]),
        "G73": (["G70", "G71", "G72", "G73"], "apportion", None),
    },
    "wallumbilla": {
        "R3": (["R2", "R3"], "apportion", None),
        "R15": (["R10", "R11", "R12", "R13", "R14", "R15"], "apportion", None),  # 16-26 Jul 1984
        "R19": (["R19", "R20"], "apportion", [1]),
        "R56": (["R55", "R56"], "apportion", None),
        "R61": (["R60", "R61"], "apportion", None),
    },
    "greenwood": {},
}
# David's corrections (2 Dec 2026): (code, bay) -> {field: value}
CORRECTIONS = {
    "greenmount": {
        ("G39", 1): {"runoff_mm": 6.01},                                   # Mulch bay: 60.1 -> 6.01
        ("G61", 1): {"sed_conc_ppm": 2415, "fans_t_ha": 1.0, "SM": 1.3, "SS": np.nan},   # transcription error
        ("G61", 2): {"sed_conc_ppm": 7990, "fans_t_ha": 3.0, "SM": 3.5, "SS": np.nan},
    },
    "wallumbilla": {
        ("R4", 1): {"SS": 1.07},
        ("R35", 3): {"sed_conc_ppm": 10000},
    },
}
DROP = {"greenmount": ["G51"]}                    # G51 duplicates G50
DATE_FIX = {"wallumbilla": {"R30": "1987-11-09"}}
RECALC_SS = {"greenmount", "wallumbilla"}         # sheet SS replaced by runoff x conc where they differ
# treatment series for the daily files
SERIES_GM = {"Burnt": "Burnt", "Incorp": "Incorporated", "Cp Incorp": "Incorporated", "Mulch": "Mulch",
             "Zero-Till": "Zero till", "Cp Zero-Till": "Zero till", "Min-Till": "Zero till", "Summer crop": "Summer crop", "Pasture": "Pasture"}
GM_8788 = ([f"G{i}" for i in range(64, 77)], {4: "Burnt", 3: "Incorporated", 2: "Mulch", 1: "", 0: "Pasture"})
SUMMER = ("sorg", "sunf", "maize")
STD = {  # normalised sheet name -> standard name
    "zerotill": "Zero-Till", "zerotil": "Zero-Till", "incorp": "Incorp", "inc": "Incorp", "mulch": "Mulch",
    "burnt": "Burnt", "mintill": "Min-Till", "notill": "No-Till", "scarifier": "Scarifier", "scarrifier": "Scarifier",
    "scarify": "Scarifier", "scarified": "Scarifier", "ststubble": "St. Stubble", "wheat": "Wheat",
    "chisel": "Chisel", "blade": "Blade", "bare": "Bare", "pasture": "Pasture", "dimpled": "Dimpled", "pitted": "Pitted",
}
# David 2 Dec 2026: Min till = zero/no/min till, mulch, blade; Tilled = scarified, incorporated.
# Chisel, dimpled, pitted (tillage surfaces) -> Tilled. Stubble, wheat and bare phases take the bay's next treatment.
GROUP_WA = {"Min-Till": "Min till", "No-Till": "Min till", "Zero-Till": "Min till", "Mulch": "Min till",
            "Mulch & Gypsum": "Min till", "Blade": "Min till", "Scarifier": "Tilled", "Incorp": "Tilled",
            "Chisel": "Tilled", "Dimpled": "Tilled", "Pitted": "Tilled", "Pasture": "Pasture", "Weedy Pasture": "Pasture"}
FOLLOW_NEXT = ("St. Stubble", "Wheat", "Bare", "Poor Wheat crop (grazed off in September)")
norm = lambda s: re.sub(r"[^a-z]", "", str(s).lower())


def std_treatment(t):
    if pd.isna(t):
        return t
    n = norm(t)
    if any(k in n for k in SUMMER):
        return "Summer crop"
    if n.startswith("wheat"):
        return "Wheat"
    return STD.get(n, str(t).strip())


def parse(raw, kind):
    """kind: runoff | sm | ss | conc | comp. Returns (value or nan, flag text or '')."""
    if raw is None or (isinstance(raw, float) and np.isnan(raw)):
        return np.nan, ""
    s = str(raw).strip()
    u = s.upper().replace(" ", "")
    if u.rstrip(".") in ("NIL",):
        return 0.0, "Nil -> 0"
    if u.startswith(("NEGL", "NEG")):
        if kind == "sm":
            return NEGL_SM, f"'{s}' -> 0.1 (Negl rule)"
        if kind == "ss":
            return NEGL_SS, f"'{s}' -> 0.01 (Negl rule)"
        return 0.0, f"'{s}' -> 0"
    if kind == "runoff" and (u.startswith(("T.F", "TF")) or "TRICKLE" in u):
        return TF, f"'{s}' -> 0.1 mm (trickle flow)"
    if u.replace(".", "") in ("ND",) or u in ("N/D", "N/R", "N/A"):
        return np.nan, f"'{s}' not determined"
    m = re.fullmatch(r"N/D\s*(\d+\.?\d*)", s.upper())
    if m:
        return float(m.group(1)), f"'{s}' -> {float(m.group(1)):g} (marked N/D)"
    m = re.fullmatch(r"(\d+\.?\d*)\s*#", s)
    if m:
        return float(m.group(1)), f"'{s}' -> {float(m.group(1)):g} (marked #)"
    if u.startswith("SEE") or u in ("#", "*", "***"):
        return np.nan, f"'{s}'"
    m = re.fullmatch(r"([\d.]+)TO([\d.]+)", u)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        return (a + b) / 2, f"range '{s}' -> midpoint {(a + b) / 2:g}"
    if u.startswith("<"):
        return np.nan, f"'{s}' (no value)"
    m = re.fullmatch(r"WEIR\(?(\d+\.?\d*)MM\)?", u)
    if m:
        return float(m.group(1)), f"'{s}' weir estimate"
    m = re.fullmatch(r"[~#*]*\s*(\d+(?:\.\d*)?|\.\d+)\s*([A-Z]|\*+|\?|/)?", s.replace(" ", "") if re.fullmatch(r"\d+ \d{3}", s) else s.replace(" ", ""))
    if m:
        v = float(m.group(1)); tag = m.group(2) or ""
        lead = s[0] if s[0] in "~#*" else ""
        what = {"***": "estimate", "?": "uncertain", "/": "", "": ""}.get(tag, f"footnote {tag}" if tag.isalpha() else tag)
        if lead == "~":
            what = "approx"
        if lead == "#":
            what = "marked #"
        if lead == "*":
            what = "marked *"
        return v, (f"'{s}' -> {v:g} ({what})" if what else f"'{s}' -> {v:g}")
    return np.nan, f"'{s}' (text)"


def series(site, r, pairing=None):
    """Treatment series for the daily runoff/sediment files. pairing: {(code, bay): package treatment}
    from compare_sheets_package.py, used for crop-phase bays at Greenmount."""
    if site == "wallumbilla":
        s = r.treatment.map(GROUP_WA)
        fol = r.treatment_sheet.astype(str).str.strip().map(std_treatment).isin(FOLLOW_NEXT) | r.treatment.isin(FOLLOW_NEXT)
        out = s.copy()
        d = pd.to_datetime(r.date)
        for bay in r.bay.unique():
            idx = r.index[r.bay == bay][np.argsort(d[r.bay == bay].values, kind="stable")]
            nxt = s[idx].where(~fol[idx]).bfill()
            out[idx[fol[idx].values]] = nxt[fol[idx]].values
        return out.fillna("")
    if site == "greenmount":
        # Rules checked bay by bay against the package treatment runoff (Dec 2026):
        #  1976-78 (G1-G12): bay 1 = Burnt, bay 2 = Incorporated, others not in the trial (Mulch from Sep 1978).
        #  Wheat/barley in crop keep the previous fallow layout; standing stubble after harvest takes the next layout.
        #  1987-88 (G64-G76): David's bay rule. Summer crop / pasture bays keep their own series.
        s = r.treatment.map(SERIES_GM)
        how = pd.Series(np.where(s.notna(), "sheet name", ""), index=r.index)
        early = r.code.isin([f"G{i}" for i in range(1, 13)])
        s[early] = r.bay[early].map({1: "Burnt", 2: "Incorporated"}).fillna(""); how[early] = "1976-78 bays (package check)"
        codes, m8788 = GM_8788
        sel = r.code.isin(codes)
        s[sel] = r.bay[sel].map(m8788); how[sel] = "1987-88 bay rule (David)"
        s[r.treatment_sheet.fillna("").astype(str).str.lower().str.startswith("sorg-st")] = "Summer crop"
        # Dec 1981 bay 4: sheets G32-G33 say Zero-till (bay 0 is also Zero-till); bay 4 is Incorporated from G34 and
        # the package pairs its G33 runoff with Incorporated -> Incorporated (confirmed by David, 3 Dec 2026)
        fix = r.code.isin(["G32", "G33"]) & (r.bay == 4)
        s[fix] = "Incorporated"; how[fix] = "Dec 1981 bay 4 sheet label Zero-till -> Incorporated (confirmed D. Freebairn, 3 Dec 2026)"
        named = s.where(~s.isin(["Summer crop", "Pasture", ""]))
        known = s.where(s != "")                       # previous series incl. summer crop (in-crop rule)
        d = pd.to_datetime(r.date)
        nm = r.treatment_sheet.fillna("").astype(str).str.lower()
        for bay in r.bay.unique():
            idx = r.index[r.bay == bay][np.argsort(d[r.bay == bay].values, kind="stable")]
            prev = known[idx].ffill(); nxt = named[idx].bfill()
            for i in idx:
                if pd.isna(s[i]):
                    if nm[i].startswith(("st-stub", "stubble", "sunf-stub")):
                        s[i] = nxt[i]; how[i] = "stubble: next fallow layout"
                    else:
                        s[i] = prev[i] if pd.notna(prev[i]) else nxt[i]; how[i] = "in crop: previous fallow layout"
        r["series_source"] = how
        return s.fillna("")
    return pd.Series("", index=r.index)


def get(df, col):
    return df[col] if col in df else pd.Series(np.nan, index=df.index)


def main(site, bay_p, ev_p, out):
    f = pd.read_csv(bay_p)
    ev = pd.read_csv(ev_p).set_index("code")
    f = f[~f.code.isin(DROP.get(site, []))].reset_index(drop=True)
    for code, d in DATE_FIX.get(site, {}).items():
        f.loc[f.code == code, "date"] = d
    r = pd.DataFrame({"site": site, "code": f.code, "date": f.date, "bay": f.bay,
                      "treatment": f.treatment.map(std_treatment), "treatment_sheet": f.treatment})
    r["cover_pct"] = f.cover_pct
    r["rain_daily_mm"] = f.code.map(ev.rain_daily_mm)
    notes = {i: [] for i in r.index}

    def val(col, kind, label):
        num, raw = get(f, col), get(f, col + "_raw")
        out_v = num.astype(float).copy()
        for i in f.index:
            if isinstance(raw[i], str):
                v, fl = parse(raw[i], kind)
                out_v[i] = v
                if fl:
                    notes[i].append(f"{label} {fl}")
        return out_v

    r["runoff_mm"] = val("runoff_mm", "runoff", "runoff")
    r["runoff_raw"] = get(f, "runoff_mm_raw")
    conc = val("sed_conc_ppm", "conc", "conc")
    r["sed_conc_ppm"] = conc
    r["rills_t_ha"] = val("rills_t_ha", "comp", "rills")
    r["fans_t_ha"] = val("fans_t_ha", "comp", "fans")
    ss = val("suspended_loss_t_ha", "ss", "SS")
    sm = val("total_soil_movement_t_ha", "sm", "SM")
    r["SS_sheet"] = get(f, "suspended_loss_t_ha_raw").where(get(f, "suspended_loss_t_ha_raw").notna(), get(f, "suspended_loss_t_ha"))
    r["SM_sheet"] = get(f, "total_soil_movement_t_ha_raw").where(get(f, "total_soil_movement_t_ha_raw").notna(), get(f, "total_soil_movement_t_ha"))
    if "bedload_material_t_ha" in f:
        r["bedload_material_sheet"] = f.bedload_material_t_ha
    for code, d in DATE_FIX.get(site, {}).items():
        for i in r.index[r.code == code]:
            notes[i].append(f"date corrected to {d}")

    # David's corrections
    for (code, bay), fix in CORRECTIONS.get(site, {}).items():
        m = (r.code == code) & (r.bay == bay)
        for fld, v in fix.items():
            target = {"SS": ss, "SM": sm, "sed_conc_ppm": conc}.get(fld)
            old = (target if target is not None else r[fld])[m]
            if target is not None:
                target[m] = v
            else:
                r.loc[m, fld] = v
            if fld == "sed_conc_ppm":
                r.loc[m, "sed_conc_ppm"] = v
            for i in r.index[m]:
                o = old[i]
                notes[i].append(f"{fld} {'' if pd.isna(o) else f'{o:g} '}-> {'blank' if pd.isna(v) else f'{v:g}'} (David)")

    qxc = r.runoff_mm * conc / 1e5
    fill = ss.isna() & qxc.notna() & (qxc > 0)
    ss[fill] = qxc[fill].round(4)
    for i in r.index[fill]:
        notes[i].append("SS = runoff x conc (blank on sheet)")
    if site in RECALC_SS:
        off = ss.notna() & qxc.notna() & (qxc > 0) & ((ss - qxc).abs() > 0.02 + 0.1 * qxc) & ~fill
        for i in r.index[off]:
            notes[i].append(f"SS {ss[i]:g} -> runoff x conc {qxc[i]:.4g} (David: recalculate)")
        ss[off] = qxc[off].round(4)
    r["SS_check_QxC"] = qxc.round(4)

    # combined events
    r["event_group"] = ""
    for summ, (members, method, gbays) in GROUPS.get(site, {}).items():
        gm = r.code.isin(members) & (r.bay.isin(gbays) if gbays else True)
        r.loc[gm, "event_group"] = f"{members[0]}-{members[-1]}"
        for i in r.index[gm & (r.code != summ)]:
            notes[i].append(f"combined event: soil movement recorded on {summ}")
        if method == "apportion":
            for bay in r.loc[(r.code == summ) & gm, "bay"]:
                tot = sm[(r.code == summ) & (r.bay == bay)].sum()
                rows = [(r.code == c) & (r.bay == bay) for c in members]
                qs = [r.loc[x, "runoff_mm"].fillna(0).sum() for x in rows]
                if tot > 0 and sum(qs) > 0:
                    for x, q in zip(rows, qs):
                        sm[x] = round(tot * q / sum(qs), 4)
                        for i in r.index[x]:
                            notes[i].append(f"{summ} total {tot:g} apportioned by runoff over {members[0]}-{members[-1]}")

    r["SS_final"] = ss
    r["SM_final"] = np.fmax(sm, ss)
    for i in r.index:
        if pd.notna(sm[i]) and pd.notna(ss[i]) and ss[i] > sm[i]:
            notes[i].append("SM raised to TSS")
        if pd.isna(sm[i]) and pd.notna(ss[i]):
            notes[i].append("SM = TSS (no book value)")
        if pd.isna(r.SM_final[i]) and (r.runoff_mm[i] or 0) > 0:
            notes[i].append("runoff but no soil movement or TSS")
    r["SM_final"] = r.SM_final.round(4)
    r["series"] = series(site, r, PAIRING)
    r["bedload_t_ha"] = (r.SM_final - r.SS_final).round(4)
    r["rule_applied"] = ["; ".join(dict.fromkeys(notes[i])) for i in r.index]
    r["notes"] = f.code.map(ev.notes)
    r.to_csv(out, index=False)
    return r


PAIRING = None

if __name__ == "__main__":
    if len(sys.argv) > 5:
        pc = pd.read_csv(sys.argv[5])
        PAIRING = {(c, b): t for c, b, t in pc[["code", "bay", "pkg_treatment"]].values}
    r = main(*sys.argv[1:5])
    print(r.rule_applied.str.split("; ").explode().str.replace(r"'[^']*'", "'…'", regex=True)
          .str.replace(r"[\d.]+", "#", regex=True).value_counts().head(30).to_string())
