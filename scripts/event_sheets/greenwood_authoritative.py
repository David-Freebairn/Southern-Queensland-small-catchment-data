"""
greenwood_authoritative.py — build the authoritative Greenwood event table from the event
summary sheets (A1–A47), applying David's rules (1 Dec 2026):

  * The event sheets are the authority.
  * 'Negl' soil movement  -> 0.1 t/ha;  'Negl' suspended loss -> 0.01 t/ha.
  * Total soil movement = max(book value, suspended load TSS).
    Where there is no book value ('#', '*', 'N.D', blank) but TSS exists, TSS is used.
  * 'Nil' runoff -> 0. 'T.F.' (trickle flow) runoff -> 0.1 mm. 'N.D' = not determined (left blank).
  * Suspended loss blank but runoff and concentration recorded -> runoff x conc / 100.

Event decisions (David, 1 Dec 2026):
  * A14 zero till: soil movement 0.1 (Negl rule).
  * A15/A16: the original lumped A15 soil movement split between A15 and A16 by each bay's runoff share.
  * A21-22, A23-25, A28-30: as on the sheets (A21 soil movement = suspended load).
  * A32-37: A37 soil movement (period total A32-A37) apportioned by runoff to A35, A36, A37.
  * A18, and sheet suspended-load values that differ from runoff x conc: as on the sheets.
  * A6 rain 57.3 mm (as in Greenwood.p51 for 21 Jun 1979; sheet shows 3.0).
  * Sorghum (all row spacings) and Sunflower -> 'Summer crop'; 'Zero Till' -> 'Zero-Till'.

Usage:
    python greenwood_authoritative.py <events_by_bay.csv from extract_event_sheets.py> <out.csv>
"""
import sys
import numpy as np
import pandas as pd

NEGL_SM, NEGL_SS = 0.1, 0.01
LUMPED = {"#", "*"}
TF_RUNOFF = 0.1
# Original lumped A15 (A15+A16) soil movement by bay, from the original event sheets before the
# 30 Nov 2026 revision (bay: t/ha). 1 Zero-Till, 2 Burnt, 3 Mulch, 4 Sunflower, 5 Incorp.
A15_A16_TOTAL = {1: 8.07, 2: 93.27, 3: 15.76, 4: 11.36, 5: 29.18}
SUMMER = {"sorghum", "sunflower"}


def std_treatment(t):
    if pd.isna(t):
        return t
    low = str(t).lower()
    if any(k in low for k in SUMMER):
        return "Summer crop"
    if low.replace("-", " ").strip() == "zero till":
        return "Zero-Till"
    return t


def main(src, out):
    f = pd.read_csv(src, parse_dates=["date"])
    r = pd.DataFrame({
        "code": f.code, "date": f.date.dt.date, "bay": f.bay,
        "treatment": f.treatment.map(std_treatment), "treatment_sheet": f.treatment,
        "cover_pct": f.cover_pct, "rain_daily_mm": f.rain_daily_mm,
        "runoff_mm": f.runoff_mm, "runoff_raw": f.get("runoff_mm_raw"),
        "sed_conc_g_L": f.sed_conc_ppm / 1000,
        "rills_t_ha": f.rills_t_ha, "fans_t_ha": f.fans_t_ha,
    })
    notes = {i: [] for i in r.index}
    add = lambda mask, txt: [notes[i].append(txt) for i in r.index[mask]]

    # runoff: trickle flow -> 0.1 mm
    tf = r.runoff_raw.astype("string").str.upper().str.startswith("T.F").fillna(False)
    r.loc[tf, "runoff_mm"] = TF_RUNOFF
    add(tf, "runoff T.F. -> 0.1 mm")

    sm_raw = f.get("total_soil_movement_t_ha_raw", pd.Series(index=f.index, dtype=object)).astype("string").str.strip()
    ss_raw = f.get("suspended_loss_t_ha_raw", pd.Series(index=f.index, dtype=object)).astype("string").str.strip()
    negl_sm = sm_raw.str.upper().eq("NEGL").fillna(False)
    negl_ss = ss_raw.str.upper().eq("NEGL").fillna(False)
    nd = sm_raw.str.upper().str.replace(".", "", regex=False).eq("ND").fillna(False)

    sm = f.total_soil_movement_t_ha.where(~negl_sm, NEGL_SM).astype(float)
    ss = f.suspended_loss_t_ha.where(~negl_ss, NEGL_SS).astype(float)
    r["SM_book_raw"] = sm_raw.where(sm_raw.notna(), f.total_soil_movement_t_ha.astype("string"))
    r["SS_book"] = f.suspended_loss_t_ha
    r["SM_book"] = f.total_soil_movement_t_ha
    add(negl_sm, "SM Negl->0.1"); add(negl_ss, "SS Negl->0.01"); add(nd, "SM not determined (N.D)")

    # suspended loss blank but runoff and conc recorded -> Q x C
    qxc = r.runoff_mm * r.sed_conc_g_L / 100
    fill = ss.isna() & qxc.notna() & (qxc > 0)
    ss[fill] = qxc[fill].round(4)
    add(fill, "SS = runoff x conc (blank on sheet)")
    r["SS_check_QxC"] = qxc.round(4)

    key = lambda code, bay: (r.code == code) & (r.bay == bay)
    # A6 rain: use climate-file value
    m = r.code == "A6"; r.loc[m, "rain_daily_mm"] = 57.3; add(m, "A6 rain 3.0 -> 57.3 mm (climate file)")
    # A14 zero till: Negl rule
    m = key("A14", 1); sm[m] = NEGL_SM; add(m, "A14 ZT SM 0.01 -> 0.1 (Negl rule)")

    # A15/A16: split original lumped total by runoff share
    for bay, tot in A15_A16_TOTAL.items():
        a, b = key("A15", bay), key("A16", bay)
        qa, qb = r.loc[a, "runoff_mm"].sum(), r.loc[b, "runoff_mm"].sum()
        if qa + qb > 0:
            sm[a] = round(tot * qa / (qa + qb), 4); sm[b] = round(tot * qb / (qa + qb), 4)
            add(a | b, f"A15+A16 total {tot} split by runoff")

    # A32-37: A37 period total apportioned by runoff to A35, A36, A37
    for bay in r.loc[r.code == "A37", "bay"]:
        tot = sm[key("A37", bay)].sum()
        rows = [key(c, bay) for c in ("A35", "A36", "A37")]
        qs = [r.loc[x, "runoff_mm"].fillna(0).sum() for x in rows]
        if tot > 0 and sum(qs) > 0:
            for x, q in zip(rows, qs):
                if q > 0:
                    sm[x] = round(tot * q / sum(qs), 4)
                    add(x, f"A37 total {tot} apportioned by runoff to A35-A37")
                elif pd.notna(sm[x].sum()) and x.any() and sm[x].notna().any():
                    add(x, "no runoff: book SM kept, not part of A37 split")

    r["SS_final"] = ss
    r["SM_final"] = np.fmax(sm, ss)
    for i in r.index:
        b, s_, raw = sm[i], ss[i], sm_raw[i]
        if pd.notna(b) and pd.notna(s_) and s_ > b: notes[i].append("SM raised to TSS")
        if pd.isna(b) and pd.notna(s_):
            notes[i].append("SM = TSS (lumped, see summary sheet)" if raw in LUMPED else
                            f"SM = TSS (book '{raw}')" if pd.notna(raw) else "SM = TSS (book blank)")
        if pd.isna(r.SM_final[i]) and r.runoff_mm[i] > 0 and not nd[i]:
            notes[i].append("runoff but no soil movement or conc recorded")
    r["rule_applied"] = ["; ".join(notes[i]) for i in r.index]
    r["bedload_t_ha"] = (r.SM_final - r.SS_final).round(4)
    r["SM_final"] = r.SM_final.round(4)
    r["notes"] = f.notes
    r.to_csv(out, index=False)
    return r


if __name__ == "__main__":
    r = main(sys.argv[1], sys.argv[2])
    print(r.rule_applied.str.split("; ").explode().value_counts().to_string())
