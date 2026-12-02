"""
regenerate_sim.py — rebuild the Greenwood daily runoff/sediment .sim from the authoritative event table.

Usage:
    python regenerate_sim.py <Greenwood_events_authoritative.csv> <event_windows.csv> <old .sim> <Greenwood.p51> <out.sim> [bay_pairing.csv]

* Each event x bay is assigned to a treatment column (Burnt, Incorp, Mulch, Zero_till, Summer_crop):
  bay 4 is the summer-crop bay throughout -> Summer_crop; other bays use the fallow name on the sheet;
  crop-phase bays (Wheat, Stubble, Oats) use the runoff pairing with the old .sim where it exists,
  otherwise the bay's treatment in the NEXT fallow (bays were reassigned at winter-crop planting).
* Each event is booked to its 9am reading day(s) (event_windows.csv, from compare_greenwood_sources.py).
  Multi-day events are split across days in proportion to the old .sim daily runoff for that column;
  if that is zero, the event goes on the window day with most rain. Events with no window go on the
  wettest of (sheet date, sheet date + 1) in the climate file.
* Soil movement and suspended load are split by the same runoff shares; concentration is the event value.
* Rainfall_mm is taken from the climate file.
"""
import io, sys
import numpy as np, pandas as pd

COLS = ["Burnt", "Incorp", "Mulch", "Zero_till", "Summer_crop"]
FALLOW = {"burnt": "Burnt", "incorp": "Incorp", "mulch": "Mulch", "zero-till": "Zero_till", "zero till": "Zero_till"}


def read_sim(p):
    lines = [l for l in open(p, encoding="latin-1").read().splitlines() if not l.startswith("//")]
    d = pd.read_csv(io.StringIO("\n".join(lines[1:])))
    d["Date"] = pd.to_datetime(d.Date, dayfirst=True)
    return d.set_index("Date")


def read_p51(p):
    lines = [l for l in open(p, encoding="latin-1").read().splitlines() if not l.startswith("//") and l.strip()]
    rows = [l.strip().rstrip(",") for l in lines[2:]]
    d = pd.read_csv(io.StringIO("\n".join(rows)), header=None, names=lines[1].split())
    d["date"] = pd.to_datetime(d.date.astype(str), format="%Y%m%d")
    return d.set_index("date").rain


def main(auth_p, win_p, sim_p, p51_p, out_p, pair_p=None):
    a = pd.read_csv(auth_p, parse_dates=["date"])
    win = pd.read_csv(win_p).set_index("code").review_window
    old = read_sim(sim_p)
    rain = read_p51(p51_p)
    log = []

    # ---- bay -> column
    a["col"] = a.treatment.str.lower().map(FALLOW)
    a["how"] = np.where(a.col.notna(), "sheet name", "")
    if pair_p:
        pr = pd.read_csv(pair_p)
        pr = pr[pr.pairing.astype(str).str.startswith("runoff only")].set_index(["code", "bay"]).treat_R
        for i in a.index[a.col.isna()]:
            k = (a.code[i], a.bay[i])
            if k in pr.index:
                a.loc[i, ["col", "how"]] = [pr[k], "runoff pairing with old .sim"]
    a = a.sort_values(["date", "bay"])
    for bay, g in a.groupby("bay"):
        nxt = g.col.bfill().ffill()
        m = g.col.isna()
        a.loc[g.index[m], "col"] = nxt[m]
        a.loc[g.index[m], "how"] = "bay's next fallow treatment"
    a.loc[a.bay == 4, ["col", "how"]] = ["Summer_crop", "bay 4 = summer-crop bay"]
    for (code, bay, t, c, h) in a[a.how.isin(["runoff pairing with old .sim", "bay's next fallow treatment"]) |
                                  ((a.bay == 4) & (a.treatment != "Summer crop"))][["code", "bay", "treatment", "col", "how"]].values:
        log.append(f"{code} bay {bay} '{t}' -> {c} ({h})")
    dup = a.groupby(["code", "col"]).size()
    for (code, col), n in dup[dup > 1].items():
        log.append(f"WARNING {code}: {n} bays map to {col}")

    # ---- book to days
    recs = []
    for code, g in a.groupby("code", sort=False):
        d0 = g.date.iloc[0]
        w = win.get(code, "")
        if isinstance(w, str) and w[:2] == "19":
            days = [pd.Timestamp(x.strip()) for x in w.split("+")]
        else:
            cand = [d0, d0 + pd.Timedelta(days=1)]
            days = [max(cand, key=lambda x: rain.get(x, 0))]
            log.append(f"{code}: no .sim record, booked to {days[0].date()} (wettest of sheet date / next day)")
        for _, b in g.iterrows():
            if pd.isna(b.col):
                continue
            q = old.reindex(days)[f"{b.col}_Runoff_mm"] if f"{b.col}_Runoff_mm" in old else pd.Series(np.nan, index=days)
            if len(days) > 1 and q.isna().any():
                # own record incomplete in the window: use the other treatments' mean daily shares
                oth = old.reindex(days)[[f"{c}_Runoff_mm" for c in COLS if c != b.col]].fillna(0)
                sh = (oth / oth.sum()).mean(axis=1, skipna=True)
                q = sh.fillna(0)
                if b.bay == g.bay.min() or True:
                    log.append(f"{code} {b.col}: old .sim incomplete in window, split by other treatments' day shares")
            q = q.fillna(0).clip(lower=0)
            if q.sum() > 0:
                share = q / q.sum()
            else:
                wettest = max(days, key=lambda x: rain.get(x, 0))
                share = pd.Series([1.0 if x == wettest else 0.0 for x in days], index=days)
            for day, s in share.items():
                if s == 0 and len(days) > 1:
                    continue
                recs.append({"Date": day, "code": code, "col": b.col,
                             "Runoff_mm": b.runoff_mm * s if pd.notna(b.runoff_mm) else np.nan,
                             "Soil_movement_t_ha": b.SM_final * s if pd.notna(b.SM_final) else np.nan,
                             "Sedconc_g_L": b.sed_conc_g_L,
                             "Suspended_sediment_t_ha": b.SS_final * s if pd.notna(b.SS_final) else np.nan})
    r = pd.DataFrame(recs)
    wide = r.pivot_table(index="Date", columns="col",
                         values=["Runoff_mm", "Soil_movement_t_ha", "Sedconc_g_L", "Suspended_sediment_t_ha"],
                         aggfunc=lambda x: x.sum(min_count=1) if x.name != "Sedconc_g_L" else x.max())
    out = pd.DataFrame(index=wide.index)
    out["Rainfall_mm"] = rain.reindex(wide.index).values
    for c in COLS:
        for v in ["Runoff_mm", "Soil_movement_t_ha", "Sedconc_g_L", "Suspended_sediment_t_ha"]:
            out[f"{c}_{v}"] = wide[(v, c)] if (v, c) in wide.columns else np.nan
    codes = r.groupby("Date").code.apply(lambda x: "+".join(sorted(set(x), key=lambda c: int(c[1:]))))
    out["Event_code"] = codes
    out = out.round(4)

    # ---- old .sim days with runoff or sediment that no sheet event covers
    cov = set(out.index)
    oldvals = old.drop(columns="Rainfall_mm").fillna(0).abs().sum(axis=1)
    dropped = old.index[(oldvals > 0) & ~old.index.isin(cov)]
    for d in dropped:
        nz = {k: v for k, v in old.loc[d].items() if k != "Rainfall_mm" and pd.notna(v) and v != 0}
        log.append(f"old .sim day {d.date()} not in any event sheet (dropped): {nz}")

    hdr = [
        "Greenwood (Acland) Surface Management runoff and erosion study  Freebairn and Wockner 1986",
        "//",
        "//  Regenerated 1 Dec 2026 from the event summary sheets A1-A47 (revised), which are the authority.",
        "//  Built by regenerate_sim.py from Greenwood_events_authoritative.csv (greenwood_authoritative.py).",
        "//  Rules: Negl soil movement 0.1 t/ha, Negl suspended 0.01 t/ha; total soil movement = max(book, suspended load);",
        "//  trickle flow 0.1 mm; N.D and unrecorded values left blank; Sorghum/Sunflower = Summer_crop.",
        "//  Events booked to 9am reading day(s); multi-day events split by the previous .sim daily runoff shares.",
        "//  Sedconc in g/L (= mg/L / 1000). Blank = not recorded. Days not listed = no runoff event.",
        "//  Rainfall_mm from Greenwood.p51. Event_code = event summary sheet(s).",
        "//",
    ]
    o = out.copy()
    o.index = o.index.strftime("%d/%m/%Y").str.lstrip("0").str.replace("/0", "/")
    o.index.name = "Date"
    with open(out_p, "w", encoding="latin-1") as fh:
        fh.write("\n".join(hdr) + "\n")
        o.to_csv(fh, float_format="%.4g", lineterminator="\n")
    return out, old, log


if __name__ == "__main__":
    out, old, log = main(*sys.argv[1:7])
    print("\n".join(log))
    print(len(out), "days written")
