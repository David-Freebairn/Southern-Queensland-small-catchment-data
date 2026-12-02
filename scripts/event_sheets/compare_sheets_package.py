"""
compare_sheets_package.py — check event summary sheets (per bay) against the data-package runoff/sediment
records (per treatment) for Greenmount or Wallumbilla.

Usage:
    python compare_sheets_package.py <site> <site>_events_by_bay.csv <site>_events.csv <package csv> <out_prefix>

Matching: each sheet event is matched to the contiguous window of package days (start d-1..d+1, end <= d+3,
not already used) whose summed runoff best matches the bays; bays are paired with package treatments
by name where the sheet names one, otherwise by runoff (optimal assignment; bays may stay unpaired).
"""
import sys, itertools, re
import numpy as np, pandas as pd
from scipy.optimize import linear_sum_assignment

NAME = {
    "greenmount": {"burnt": "Burnt", "incorp": "Incorporated", "cpincorp": "Incorporated", "mulch": "Mulch",
                   "zerotill": "Zero till", "zerotil": "Zero till", "cpzerotill": "Zero till"},
    "wallumbilla": {"mintill": "Min till", "notill": "Min till", "zerotill": "Min till", "z": "Min till",
                    "scarifier": "Tilled", "scarified": "Tilled", "scarify": "Tilled", "scarrifier": "Tilled",
                    "chisel": "Tilled", "blade": "Tilled", "dimpled": "Tilled", "pasture": "Pasture",
                    "weedypasture": "Pasture"},
}
SUMMER = ("sorg", "sunf", "maize", "pasture")  # summer-crop / pasture bays may stay unpaired
MAXSPAN = 1  # window covers at most two consecutive days
norm = lambda s: re.sub(r"[^a-z]", "", str(s).lower())


def main(site, bay_p, ev_p, pkg_p, out):
    global MAXSHIFT
    MAXSHIFT = 2 if site == "wallumbilla" else 1
    s = pd.read_csv(bay_p, parse_dates=["date"])
    ev = pd.read_csv(ev_p, parse_dates=["date"]).sort_values("date")
    p = pd.read_csv(pkg_p, parse_dates=["date"])
    if "soil_movement_t_ha" not in p:
        p["soil_movement_t_ha"] = np.nan
    p = p[(p.runoff_mm.fillna(0) > 0) | (p.soil_movement_t_ha.fillna(0) > 0) | (p.suspended_sediment_t_ha.fillna(0) > 0)]
    TR = sorted(p.treatment.unique())
    days = sorted(p.date.unique())
    names = NAME[site]
    used, rows, evlog = set(), [], []
    for _, e in ev.iterrows():
        if pd.isna(e.date):
            continue
        bays = s[s.code == e.code]
        d = e.date
        cands = [x for x in days if d - pd.Timedelta(days=1) <= x <= d + pd.Timedelta(days=MAXSHIFT + 2) and x not in used]
        best = None
        for i, j in itertools.combinations_with_replacement(range(len(cands)), 2):
            if (cands[i] - d).days > MAXSHIFT:
                continue
            win = cands[i:j + 1]
            if (win[-1] - win[0]).days > MAXSPAN:
                continue
            if any((b - a).days > 2 for a, b in zip(win[:-1], win[1:])):
                continue
            agg = p[p.date.isin(win)].groupby("treatment").agg(Q=("runoff_mm", "sum"), SM=("soil_movement_t_ha", lambda x: x.sum(min_count=1)),
                                                              SS=("suspended_sediment_t_ha", lambda x: x.sum(min_count=1))).reindex(TR)
            qb = bays.runoff_mm.values; ok = ~np.isnan(qb)
            if not ok.any():
                continue
            M = np.nan_to_num(np.abs(qb[ok][:, None] - agg.Q.fillna(0).values[None, :]), nan=999)
            nm = [names.get(norm(t)) for t in bays.treatment.values[ok]]
            free = [any(k in norm(t) for k in SUMMER) for t in bays.treatment.values[ok]]
            D = np.full((ok.sum(), ok.sum()), 0.0) + np.where(free, 0.05, np.abs(qb[ok]) + 0.05)[:, None]
            C = np.hstack([M, D]); ri, ci = linear_sum_assignment(C); cq = C[ri, ci].sum()
            cn = sum(M[k, TR.index(n)] if n in TR else (0.05 if free[k] else M[k].min()) for k, n in enumerate(nm))
            use_n = any(nm) and len(set(n for n in nm if n)) == sum(1 for n in nm if n) and cn <= cq + 0.1 + 0.02 * np.abs(qb[ok]).sum()
            bo = bays.bay.values[ok]
            asg = {int(bo[k]): n for k, n in enumerate(nm) if n} if use_n else {int(bo[a]): TR[b] for a, b in zip(ri, ci) if b < len(TR)}
            key = (min(cn, cq) if use_n else cq, abs(len(win) - 1))
            if best is None or key < best[0]:
                best = (key, win, agg, asg)
        if best is None:
            evlog.append({"code": e.code, "date": d.date(), "window": "none"})
            continue
        _, win, agg, asg = best
        used.update(win)
        err = []
        for _, b in bays.iterrows():
            t = asg.get(int(b.bay))
            r = agg.loc[t] if t is not None else None
            row = {"code": e.code, "date": d.date(), "bay": b.bay, "treatment": b.treatment, "pkg_treatment": t,
                   "Q_sheet": b.runoff_mm, "Q_pkg": r.Q if r is not None else np.nan,
                   "SM_sheet": b.total_soil_movement_t_ha, "SM_pkg": r.SM if r is not None else np.nan,
                   "SS_sheet": b.suspended_loss_t_ha, "SS_pkg": r.SS if r is not None else np.nan}
            if r is not None and pd.notna(b.runoff_mm):
                err.append(abs(b.runoff_mm - r.Q))
            rows.append(row)
        evlog.append({"code": e.code, "date": d.date(), "window": " + ".join(str(pd.Timestamp(w).date()) for w in win),
                      "max_runoff_diff": round(max(err), 2) if err else np.nan})
    m = pd.DataFrame(rows); el = pd.DataFrame(evlog)
    unused = p[~p.date.isin(used) & (p.runoff_mm > 0)]
    m.to_csv(out + "_compare.csv", index=False); el.to_csv(out + "_windows.csv", index=False)
    unused.to_csv(out + "_pkg_days_unmatched.csv", index=False)
    return m, el, unused


if __name__ == "__main__":
    m, el, un = main(*sys.argv[1:6])
    print(el.to_string())
    print("package runoff days not matched to a sheet:", len(un))
    print(un.groupby(un.date.dt.year).size().to_dict())
