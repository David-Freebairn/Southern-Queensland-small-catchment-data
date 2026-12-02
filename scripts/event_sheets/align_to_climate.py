"""
align_to_climate.py — rebook event-sheet events that sit a day off the climate file's rain (Dec 2026, David).

Rule (per event): if any booked day has runoff >= 1 mm and climate rain < half of it, the whole event (all its days
and series) moves by -1, 0 or +1 day, whichever maximises the runoff-weighted climate rain (and beats no shift by 20 %). Rows landing on a day that already holds another event are summed (event codes joined).

Usage:
    python align_to_climate.py greenmount|wallumbilla <regenerated.csv> <climate.csv> <out.csv>
    python align_to_climate.py greenwood  <regenerated.sim> <climate.csv> <out.sim>
"""
import io, sys
import numpy as np, pandas as pd


def shifts(days_q, rain):
    """days_q: DataFrame date, code, q (max runoff over series). Returns {code: +-1}.
    Event-level: an event is a candidate if any booked day has runoff >= 1 mm and climate rain < half of it; it then
    moves by the shift (-1, 0, +1) that maximises the runoff-weighted climate rain sum(q_d * rain(d + shift))."""
    out = {}
    for code, g in days_q.groupby("code"):
        trig = any(r.q >= 1 and rain.get(r.date, 0.0) < 0.5 * r.q for r in g.itertuples())
        if not trig:
            continue
        score = {k: sum(r.q * rain.get(r.date + pd.Timedelta(days=k), 0.0) for r in g.itertuples()) for k in (-1, 0, 1)}
        best = max(score, key=lambda k: (score[k], k == 0))
        if best != 0 and score[best] > 1.2 * score[0]:
            out[code] = best
    return out


NUM = ["runoff_mm", "soil_movement_t_ha", "suspended_sediment_t_ha"]
TR_GW = ["Burnt", "Incorp", "Mulch", "Zero_till", "Summer_crop"]
V_GW = {"Runoff_mm": "runoff_mm", "Soil_movement_t_ha": "soil_movement_t_ha",
        "Suspended_sediment_t_ha": "suspended_sediment_t_ha", "Sedconc_g_L": "conc"}


def resplit(L, rain, log):
    """Multi-day events: each series' event total re-split over the event's days by climate rain share."""
    out = []
    for code, g in L[L.event_code != ""].groupby("event_code"):
        days = sorted(g.date.unique())
        if len(days) < 2:
            out.append(g); continue
        w = pd.Series([rain.get(d, 0.0) for d in days], index=days)
        if w.sum() <= 0:
            out.append(g); continue
        w = w / w.sum()
        for t, gt in g.groupby("treatment"):
            tot = {c: gt[c].sum(min_count=1) for c in NUM}
            for d, f in w.items():
                if f <= 0:
                    continue
                row = gt.iloc[0].copy(); row["date"] = d
                for c in NUM:
                    row[c] = tot[c] * f if pd.notna(tot[c]) else np.nan
                if "conc" in gt:
                    row["conc"] = gt["conc"].max()
                out.append(row.to_frame().T)
        log.append(f"{code}: split by climate rain over " + ", ".join(f"{pd.Timestamp(d).date()} {f:.0%}" for d, f in w.items()))
    rest = L[L.event_code == ""]
    return pd.concat([rest] + out, ignore_index=True)


def shift_events(L, rain, log):
    ev = L[L.event_code != ""]
    dq = ev.groupby(["date", "event_code"]).runoff_mm.max().reset_index().rename(columns={"event_code": "code", "runoff_mm": "q"})
    for code, s in shifts(dq, rain).items():
        m = L.event_code == code
        log.append(f"{code}: " + ", ".join(str(x) for x in sorted(set(pd.to_datetime(L.loc[m, "date"]).dt.date))) + f" -> {s:+d} day")
        L.loc[m, "date"] = L.loc[m, "date"] + pd.Timedelta(days=s)
    return L


def combine(L):
    agg = {c: (c, lambda x: pd.to_numeric(x).sum(min_count=1)) for c in NUM}
    if "conc" in L:
        agg["conc"] = ("conc", lambda x: pd.to_numeric(x).max())
    for c in ("n_bays", "source"):
        if c in L:
            agg[c] = (c, "first")
    return L.groupby(["date", "treatment"], as_index=False).agg(
        **agg, event_code=("event_code", lambda x: "+".join(dict.fromkeys(v for v in x if v))))


def main(site, src, clim, dst):
    rain = pd.read_csv(clim, parse_dates=["date"]).set_index("date").rain_mm
    log = []
    if site in ("greenmount", "wallumbilla"):
        g = pd.read_csv(src, parse_dates=["date"])
        g["event_code"] = g.event_code.fillna("").astype(str)
        g["source"] = g.source.fillna("")
        ev = g[(g.event_code != "") | (g.source == "package only")]
        L = combine(shift_events(resplit(ev.copy(), rain, log), rain, log))
        if site == "wallumbilla":
            span = pd.date_range(g.date.min(), g.date.max())
            full = pd.MultiIndex.from_product([span, sorted(g.treatment.unique())], names=["date", "treatment"])
            L = L.set_index(["date", "treatment"]).reindex(full).reset_index()
            for c in NUM:
                L[c] = L[c].where(L.source.notna(), 0.0)
            L["source"] = L.source.fillna(""); L["event_code"] = L.event_code.fillna("")
        L["rain_mm"] = L.date.map(rain)
        L = L[["date", "treatment", "rain_mm"] + NUM + ["event_code", "n_bays", "source"]].sort_values(["date", "treatment"])
        L.to_csv(dst, index=False, float_format="%.4g", date_format="%Y-%m-%d")
    else:
        txt = open(src, encoding="latin-1").read().splitlines()
        hdr = [l for l in txt if l.startswith("//") and "align_to_climate" not in l]
        title = next(l for l in txt if not l.startswith("//"))
        body = [l for l in txt if not l.startswith("//")][1:]
        cols0 = pd.read_csv(io.StringIO(body[0] + "\n")).columns.tolist()
        d = pd.read_csv(io.StringIO("\n".join(body)))
        d["Date"] = pd.to_datetime(d.Date, dayfirst=True)
        rows = []
        for _, r in d.iterrows():
            for t in TR_GW:
                rows.append({"date": r.Date, "treatment": t, "event_code": str(r.Event_code) if pd.notna(r.Event_code) else "",
                             **{v: r.get(f"{t}_{k}") for k, v in V_GW.items()}})
        L = pd.DataFrame(rows)
        L = combine(shift_events(resplit(L, rain, log), rain, log))
        W = pd.DataFrame({"Date": sorted(L.date.unique())})
        for t in TR_GW:
            x = L[L.treatment == t].set_index("date")
            for k, v in V_GW.items():
                W[f"{t}_{k}"] = W.Date.map(x[v])
        W["Event_code"] = W.Date.map(L.groupby("date").event_code.first())
        W["Rainfall_mm"] = W.Date.map(rain)
        W = W[cols0]
        W["Date"] = W.Date.dt.strftime("%d/%m/%Y").str.lstrip("0").str.replace("/0", "/")
        hdr = hdr[:-1] + ["//  3 Dec 2026 (align_to_climate.py): multi-day events re-split by climate rain share; events a day off the "
                          "climate rain rebooked: " + ("; ".join(l for l in log if "->" in l) or "none"), hdr[-1]]
        with open(dst, "w", encoding="latin-1") as fh:
            fh.write(title + "\n" + "\n".join(hdr) + "\n")
            W.to_csv(fh, index=False, float_format="%.4g", lineterminator="\n")
    print("\n".join(log) or "no changes")


if __name__ == "__main__":
    main(*sys.argv[1:5])
