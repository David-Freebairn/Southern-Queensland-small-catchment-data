"""
compare_greenwood_sources.py — consistency check of Greenwood event data across three sources:

  S  event summary sheets (A1..A47), per bay       -> via extract_event_sheets.py output
  R  runoff/sediment data review (daily, per fallow treatment)
  T  event statistics summary, 'Load concentration' event list (no dates)

Usage:
    python compare_greenwood_sources.py <events_by_bay.csv> <review.xlsx> <stats.xlsx> <out.csv>

Matching
  * Each sheet event is matched to a contiguous window of review days starting d-1..d+1 and
    ending by d+3 (review dates are usually the 9am reading, one day after the sheet date;
    multi-day storms are summed on the sheet). The window giving the smallest runoff mismatch
    (then rain mismatch) is chosen.
  * Bays are paired with review treatments two ways: by name (fallow names on the sheet) and
    by runoff (optimal assignment). Disagreements are flagged; runoff pairing is used.
  * Stats rows are dated by matching treatment + runoff to the S/R table.
"""
import sys, itertools, re
import numpy as np, pandas as pd, openpyxl
from scipy.optimize import linear_sum_assignment

TR = ["Burnt", "Incorp", "Mulch", "Zero_till"]
NAME = {"burnt": "Burnt", "incorp": "Incorp", "mulch": "Mulch", "zerotill": "Zero_till"}
norm = lambda s: re.sub(r"[^a-z]", "", str(s).lower())


def read_review(p):
    ws = openpyxl.load_workbook(p, data_only=True).active
    rows = [r for r in ws.iter_rows(values_only=True) if any(v is not None for v in r)]
    hi = next(i for i, r in enumerate(rows) if r[0] == "Date")
    df = pd.DataFrame(rows[hi + 1:], columns=rows[hi])
    df.columns = [str(c).replace("Zero-till", "Zero_till") for c in df.columns]
    df["Date"] = pd.to_datetime(df["Date"])
    long = []
    for t in TR:
        long.append(pd.DataFrame({
            "date": df.Date, "rain": df.Rainfall_mm, "treat": t,
            "Q": df[f"{t}_Runoff_mm"], "SM": df[f"{t}_Soil_movement_t_ha"],
            "C": df[f"{t}_Sedconc_gm_L"], "SS": df[f"{t}_Suspended_sediment_t_ha"]}))
    return df, pd.concat(long)


def read_stats(p):
    ws = openpyxl.load_workbook(p, data_only=True)["Load concentration"]
    rows = list(ws.iter_rows(values_only=True))
    hi = next(i for i, r in enumerate(rows) if r[0] == "Site")
    df = pd.DataFrame(rows[hi + 1:], columns=["site", "treat_T", "rain_T", "I30_T", "Q_T", "SM_T"])
    return df[df.site == "Greenwood"].reset_index(drop=True)


def main(sheet_csv, review_p, stats_p, out_p):
    s = pd.read_csv(sheet_csv, parse_dates=["date"])
    rev_wide, rev = read_review(review_p)
    days = sorted(rev.date.unique())
    st = read_stats(stats_p)

    ev = s.groupby(["code", "date"], as_index=False).first()[["code", "date", "rain_daily_mm", "rain_storm_mm", "notes"]]
    ev = ev.sort_values("date").reset_index(drop=True)
    rows, ev_log = [], []
    used = {}
    for _, e in ev.iterrows():
        bays = s[s.code == e.code].copy()
        d = e.date
        best = None
        cands = [x for x in days if d - pd.Timedelta(days=1) <= x <= d + pd.Timedelta(days=3) and x not in used]
        for i, j in itertools.combinations_with_replacement(range(len(cands)), 2):
            if (cands[i] - d).days > 1:
                continue
            win = cands[i:j + 1]
            # contiguous in calendar? allow gaps of 1 day (no-runoff days aren't listed)
            if any((b - a).days > 2 for a, b in zip(win[:-1], win[1:])):
                continue
            agg = rev[rev.date.isin(win)].groupby("treat").agg(Q=("Q", "sum"), SM=("SM", "sum"), SS=("SS", "sum"),
                                                               C=("C", "max"), nC=("C", lambda x: (x > 0).sum()))
            # multi-day: event conc = load / runoff (flow-weighted); single day: as recorded
            fw = (100 * agg.SS / agg.Q).where(agg.Q > 0)
            agg["C"] = np.where(agg.nC > 1, fw, agg.C)
            rain = rev_wide[rev_wide.Date.isin(win)].Rainfall_mm.sum()
            qb = bays.runoff_mm.values
            ok = ~np.isnan(qb)
            rq = agg.reindex(TR).Q.values
            if ok.sum() == 0:
                cost, assign = np.nan, {}
            else:
                nb = int(ok.sum())
                M = np.nan_to_num(np.abs(qb[ok][:, None] - rq[None, :]), nan=999)
                # dummy columns: a bay may be left unpaired (summer-crop bay, not in review)
                fallow = np.array([NAME.get(norm(t)) is not None for t in bays.treatment.values[ok]])
                # leaving a fallow-named bay unpaired costs its runoff; a crop-named bay costs ~0
                D = np.full((nb, nb), 0.0) + np.where(fallow, np.abs(qb[ok]) + 0.05, 0.05)[:, None]
                ri, ci = linear_sum_assignment(np.hstack([M, D]))
                cost_q = np.hstack([M, D])[ri, ci].sum()
                bay_ok = bays.bay.values[ok]
                assign_q = {int(bay_ok[a]): TR[b] for a, b in zip(ri, ci) if b < len(TR)}
                # name-based pairing cost
                names = [NAME.get(norm(t)) for t in bays.treatment.values[ok]]
                cost_n = sum(M[k, TR.index(n)] if n else 0.05 for k, n in enumerate(names))
                assign_n = {int(bay_ok[k]): n for k, n in enumerate(names) if n}
                use_names = any(names) and len(set(n for n in names if n)) == sum(1 for n in names if n) \
                    and cost_n <= cost_q + 0.1 + 0.02 * np.nansum(np.abs(qb))
                cost, assign = (cost_n, assign_n) if use_names else (cost_q, assign_q)
                assign = {k: (v, assign_q.get(k)) for k, v in assign.items()} | \
                         {k: (None, v) for k, v in assign_q.items() if k not in assign}
            rain_err = abs(rain - (e.rain_daily_mm if pd.notna(e.rain_daily_mm) else rain))
            key = (np.inf if np.isnan(cost) else cost, rain_err)
            if best is None or key < best[0]:
                best = (key, win, agg, rain, assign)
        if best is None:
            ev_log.append({"code": e.code, "date": d.date(), "review_window": "none (no review record)"})
            for _, b in bays.iterrows():
                rows.append({"code": e.code, "date": d.date(), "bay": b.bay, "treat_S": b.treatment})
            continue
        (cost, rain_err), win, agg, rain, assign = best
        for w in win:
            used.setdefault(w, []).append(e.code)
        ev_log.append({"code": e.code, "date": d.date(),
                       "review_window": " + ".join(str(pd.Timestamp(w).date()) for w in win),
                       "rain_S_daily": e.rain_daily_mm, "rain_S_storm": e.rain_storm_mm, "rain_R": rain,
                       "runoff_mismatch_mm": np.nan})
        paired_err = []
        for _, b in bays.iterrows():
            byname = NAME.get(norm(b.treatment))
            chosen, byq = assign.get(int(b.bay), (None, None))
            t = chosen or byq
            if pd.isna(b.runoff_mm):
                t = byname
            pair = ("name+runoff agree" if byname and byq == byname else
                    "name (runoff can't discriminate)" if byname and chosen == byname else
                    "runoff only (crop name on sheet)" if t and not byname else
                    "NAME/RUNOFF DISAGREE" if byname and t and t != byname else
                    "name only, no runoff on sheet" if byname else "unpaired (summer crop bay?)")
            r = agg.loc[t] if t in agg.index else None
            if r is not None and pd.notna(b.runoff_mm):
                paired_err.append(abs(b.runoff_mm - r.Q))
            rows.append({
                "code": e.code, "date": d.date(), "bay": b.bay, "treat_S": b.treatment, "treat_R": t,
                "pairing": pair, "review_days": len(win),
                "Q_S": b.runoff_mm, "Q_R": r.Q if r is not None else np.nan,
                "SM_S": b.total_soil_movement_t_ha, "SM_S_raw": b.get("total_soil_movement_t_ha_raw"),
                "SM_R": r.SM if r is not None else np.nan,
                "C_S_gL": b.sed_conc_ppm / 1000 if pd.notna(b.sed_conc_ppm) else np.nan,
                "C_R_gL": r.C if r is not None else np.nan,
                "SS_S": b.suspended_loss_t_ha, "SS_R": r.SS if r is not None else np.nan,
                "rills_S": b.rills_t_ha, "fans_S": b.fans_t_ha, "notes_S": e.notes})
        ev_log[-1]["runoff_mismatch_mm"] = round(max(paired_err), 2) if paired_err else np.nan
        ev_log[-1]["bays_paired"] = len(paired_err)
    m = pd.DataFrame(rows)
    # bedload = soil movement - suspended
    m["BL_S"] = m.SM_S - m.SS_S
    m["BL_R"] = m.SM_R - m.SS_R
    # internal consistency of each source: SS = Q x C / 100 (mm, g/L -> t/ha)
    m["SS_S_calc"] = m.Q_S * m.C_S_gL / 100
    m["SS_R_calc"] = m.Q_R * m.C_R_gL / 100

    # ---- stats rows: date them by treatment + runoff
    m["key_t"] = m.treat_S.map(norm).str.replace("zerotill", "zerotill")
    st["key_t"] = st.treat_T.map(norm)
    st["match"] = ""
    for c in ["Q_T", "SM_T", "rain_T", "I30_T"]:
        m[c] = np.nan
    m["T_matched_on"] = ""
    for i, t in st.iterrows():
        cand = m[((m.key_t == t.key_t) | (m.treat_R.map(lambda x: norm(x)) == t.key_t)) & m.Q_T.isna()].copy()
        dq = np.minimum((cand.Q_S - t.Q_T).abs().fillna(999), (cand.Q_R - t.Q_T).abs().fillna(999))
        dsm = np.fmin((cand.SM_S - t.SM_T).abs(), (cand.SM_R - t.SM_T).abs()).fillna(0)
        score = dq + 0.01 * dsm
        if len(cand) and score.min() < 0.06:
            j = score.idxmin()
            if pd.notna(m.at[j, "Q_T"]):
                st.at[i, "match"] = f"DUPLICATE of {m.at[j,'code']} bay {m.at[j,'bay']}"
                continue
            for c in ["Q_T", "SM_T", "rain_T", "I30_T"]:
                m.at[j, c] = t[c]
            src = "sheet" if abs(m.at[j, "Q_S"] - t.Q_T) < 0.06 else "review"
            m.at[j, "T_matched_on"] = f"runoff = {src}"
            st.at[i, "match"] = f"{m.at[j,'code']} bay {m.at[j,'bay']}"
        else:
            st.at[i, "match"] = "NO MATCH"

    # ---- flags
    def close(a, b, rel=0.05, ab=0.02):
        return (a - b).abs() <= np.maximum(ab, rel * np.maximum(a.abs(), b.abs()))
    f = []
    both = m.Q_S.notna() & m.Q_R.notna()
    m["flag_Q"] = np.where(both & ~close(m.Q_S, m.Q_R), "Q S vs R", "")
    smb = m.SM_S.notna() & m.SM_R.notna()
    m["flag_SM"] = np.where(smb & ~close(m.SM_S, m.SM_R, 0.05, 0.05), "SM S vs R", "")
    ssb = m.SS_S.notna() & m.SS_R.notna()
    m["flag_SS"] = np.where(ssb & ~close(m.SS_S, m.SS_R, 0.1, 0.02), "SS S vs R", "")
    cb = (m.C_S_gL > 0) & (m.C_R_gL > 0)
    m["flag_C"] = np.where(cb & ~close(m.C_S_gL, m.C_R_gL, 0.05, 0.01), "conc S vs R", "")
    m["flag_BL"] = np.where((m.BL_S < -0.005) | (m.BL_R < -0.005), "negative bedload", "")
    m["flag_T"] = np.where(m.Q_T.notna() & (m.SM_T.notna()) &
                           ~(close(m.SM_T, m.SM_R.fillna(-9), 0.05, 0.02) | close(m.SM_T, m.SM_S.fillna(-9), 0.05, 0.02)),
                           "stats SM matches neither", "")
    m["flags"] = m[[c for c in m if c.startswith("flag_")]].apply(lambda r: "; ".join(x for x in r if x), axis=1)
    m = m.drop(columns=["key_t"] + [c for c in m if c.startswith("flag_")])

    # review days not used by any sheet event (with runoff)
    unused = rev_wide[~rev_wide.Date.isin(list(used)) &
                      (rev_wide[[f"{t}_Runoff_mm" for t in TR]].fillna(0).sum(axis=1) > 0)]
    multi = {str(pd.Timestamp(k).date()): v for k, v in used.items() if len(v) > 1}
    return m, pd.DataFrame(ev_log), st, unused, multi


if __name__ == "__main__":
    m, ev, st, unused, multi = main(*sys.argv[1:4], sys.argv[4])
    m.to_csv(sys.argv[4], index=False)
    ev.to_csv(sys.argv[4].replace(".csv", "_events.csv"), index=False)
    st.to_csv(sys.argv[4].replace(".csv", "_stats_rows.csv"), index=False)
    print("review days with runoff not matched to a sheet:", unused.Date.dt.date.tolist())
    print("review days claimed by >1 sheet event:", multi)
