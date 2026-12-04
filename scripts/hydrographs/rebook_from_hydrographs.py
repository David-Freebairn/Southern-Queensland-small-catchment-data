"""Rebook multi-day events to 9am days using the RRUMS point-break hydrographs (Dec 2026, D. Freebairn).

Only events whose bays' recorder clocks agree are rebooked: at least two bays with >= 1 mm runoff and their times of
peak runoff rate within 3 h of each other. Days are 9am-to-9am, labelled as in the site's daily_climate.csv: by the
day the 24 h starts at Greenmount (--day start, default) and by the day it ends at Greenwood (--day end).
For each treatment the event totals in the runoff table are kept; they are shared between the event's sheets (codes)
by the sheet values, and each sheet's share is spread over days by that bay's hydrograph. A cluster (sheets joined in
one table row) is rebooked only if every sheet in it agrees and every treatment with runoff has a hydrograph, and only if
it does not add days with more runoff than climate-file rain (runoff >= 1 mm).

Usage: python rebook_from_hydrographs.py <pointbreak.txt> <events_by_bay.csv> <events_runoff_sediment.csv> <daily_climate.csv> <out.csv> <log.csv> [--day start|end]
events_by_bay.csv needs a `series` column (the treatment each bay's values went to in the runoff table).
"""
import sys, pandas as pd, numpy as np
from rrums_pointbreak import parse, match

PB, EB, TAB, CLIM, OUT, LOG = sys.argv[1:7]
DAY_OFFSET = pd.Timedelta(hours=15) if "--day" in sys.argv and sys.argv[sys.argv.index("--day") + 1] == "end" else pd.Timedelta(hours=-9)
E = pd.read_csv(EB, parse_dates=["date"])
R = match(parse(PB), E)
T = pd.read_csv(TAB, parse_dates=["date"])
rain = pd.read_csv(CLIM, parse_dates=["date"]).set_index("date").rain_mm
NUM = ["runoff_mm", "soil_movement_t_ha", "suspended_sediment_t_ha"]

# clock agreement per sheet
agree, fr = {}, {}   # fr[(code, treatment)] = Series day -> fraction of runoff
for code in {r["code"] for r in R if r["code"]}:
    rs = [r for r in R if r["code"] == code and r["runoff_mm"] >= 1]
    pk = []
    for r in rs:
        t, best = r["start"], (-1, None)
        for v, dt in r["inc"]:
            if dt and v / dt > best[0]: best = (v / dt, t + pd.Timedelta(minutes=dt / 2))
            t += pd.Timedelta(minutes=dt)
        pk.append(best[1])
    agree[code] = "agree" if len(pk) >= 2 and (max(pk) - min(pk)) <= pd.Timedelta(hours=3) else ("clocks disagree" if len(pk) >= 2 else "fewer than two bays with >= 1 mm to compare clocks")
for r in R:
    if not r["code"] or not r["treatment"] or r["runoff_mm"] <= 0: continue
    t, d = r["start"], {}
    for v, dt in r["inc"]:
        day = (t + pd.Timedelta(minutes=dt / 2) + DAY_OFFSET).normalize()
        d[day] = d.get(day, 0) + v; t += pd.Timedelta(minutes=dt)
    s = pd.Series(d); k = (r["code"], r["treatment"])
    fr[k] = fr[k].add(s, fill_value=0) if k in fr else s
fr = {k: v / v.sum() for k, v in fr.items() if v.sum() > 0}

sheet = E[E.series.notna()].groupby(["code", "series"]).agg(runoff_mm=("runoff_mm", "mean"), soil_movement_t_ha=("SM_final", "mean"),
                                                            suspended_sediment_t_ha=("SS_final", "mean"))
T["codes"] = T.event_code.fillna("").str.split("+")
# clusters of sheets joined in table rows
parent = {}
def find(a):
    while parent.setdefault(a, a) != a: a = parent[a]
    return a
for cs in T.codes:
    cs = [c for c in cs if c]
    for c in cs: find(c)
    for c in cs[1:]: parent[find(c)] = find(cs[0])
clusters = {}
for c in list(parent): clusters.setdefault(find(c), set()).add(c)

def conflicts(df):
    """Days with runoff >= 1 mm and more runoff than climate-file rain. A hydrograph whose recession runs past 9am
    puts runoff on a day without the rain that made it, which a daily model cannot reproduce."""
    x = df[df.runoff_mm >= 1]
    return int((x.date.map(rain).fillna(0) < x.runoff_mm).sum())

log, drop, added = [], pd.Series(False, index=T.index), []
for root, cs in sorted(clusters.items()):
    rows = T.codes.apply(lambda l: bool(set(l) & cs))
    sub = T[rows]
    if any(agree.get(c, "no hydrographs") != "agree" for c in cs):
        why = "; ".join(sorted(f"{c}: {agree.get(c, 'no hydrographs')}" for c in cs if agree.get(c) != "agree"))
        log.append(dict(sheets="+".join(sorted(cs)), action="left as is", reason=why)); continue
    new, skipped = [], []
    for tr, g in sub.groupby("treatment"):
        tot = g[NUM].sum(min_count=1)
        need = [c for c in cs if (c, tr) in sheet.index and (sheet.loc[(c, tr), "runoff_mm"] or 0) > 0]
        if not need or any((c, tr) not in fr for c in need):
            new.append(g); skipped.append(tr); continue
        days = {}
        for col in NUM:
            if pd.isna(tot[col]): continue
            w = pd.Series({c: sheet.loc[(c, tr), col] if (c, tr) in sheet.index else np.nan for c in need}).fillna(0)
            if w.sum() <= 0: w = pd.Series({c: sheet.loc[(c, tr), "runoff_mm"] for c in need})
            w = w / w.sum()
            for c in need:
                for d, f in fr[(c, tr)].items():
                    days.setdefault(d, {}).setdefault(col, 0.0)
                    days[d][col] += tot[col] * w[c] * f
                    days[d].setdefault("codes", set()).add(c)
        base = g.iloc[0]
        for d, v in sorted(days.items()):
            row = base.copy(); row["date"] = d
            for col in NUM: row[col] = v.get(col, np.nan) if pd.notna(tot[col]) else np.nan
            row["event_code"] = "+".join(sorted(v["codes"], key=lambda c: (int("".join(ch for ch in c if ch.isdigit())), c)))
            if "source" in row: row["source"] = "event sheet; days from hydrograph"
            row["_made"] = True
            new.append(row.to_frame().T)
    N = pd.concat(new, ignore_index=True)
    for col in NUM: N[col] = pd.to_numeric(N[col])
    made = N["_made"].eq(True) if "_made" in N else pd.Series(False, index=N.index)
    N = N[~made | (N.runoff_mm.fillna(0) > 0.005) | N.soil_movement_t_ha.notna()].drop(columns="_made", errors="ignore")   # rows passed through unchanged are kept
    N["date"] = pd.to_datetime(N.date)
    if conflicts(N) > conflicts(sub):
        log.append(dict(sheets="+".join(sorted(cs)), action="left as is", reason=f"hydrograph days conflict with climate rain ({conflicts(N)} vs {conflicts(sub)} days)")); continue
    before = sub.groupby(["date", "treatment"]).runoff_mm.sum(); after = N.groupby(["date", "treatment"]).runoff_mm.sum()
    moved = (after.sub(before, fill_value=0).abs().sum()) / 2
    drop |= rows; added.append(N)
    log.append(dict(sheets="+".join(sorted(cs)), action="rebooked" if moved > 0.05 else "unchanged (already on hydrograph days)",
                    reason=f"{moved:.1f} mm moved" + (f"; no hydrograph for {', '.join(skipped)}" if skipped else "")))

COLS = [c for c in T.columns if c != "codes"]
keep = pd.concat([T[~drop]] + added, ignore_index=True).drop(columns="codes")
keep["date"] = pd.to_datetime(keep.date)
# rows landing on the same day and treatment are summed (concentration: the larger)
agg = {c: (c, lambda x: pd.to_numeric(x).sum(min_count=1)) for c in NUM}
codes = lambda x: "+".join(sorted(dict.fromkeys(v for v in "+".join(x.dropna()).split("+") if v), key=lambda c: (int("".join(ch for ch in c if ch.isdigit())), c)))
for c in COLS:
    if c in NUM or c in ("date", "treatment", "rain_mm"): continue
    agg[c] = (c, codes) if c == "event_code" else ((c, lambda x: pd.to_numeric(x).max()) if c == "sediment_conc_g_l" else (c, "first"))
keep = keep.groupby(["date", "treatment"], as_index=False).agg(**agg)
keep["rain_mm"] = keep.date.map(rain)
if "n_bays" in keep: keep["n_bays"] = pd.to_numeric(keep.n_bays).round().astype("Int64")
keep = keep[COLS].sort_values(["date", "treatment"])
keep.to_csv(OUT, index=False, float_format="%.4g", date_format="%Y-%m-%d")
L = pd.DataFrame(log); L.to_csv(LOG, index=False)
print(L.action.value_counts().to_string()); print("totals before/after:", T[NUM].sum().round(2).tolist(), keep[NUM].sum().round(2).tolist())
print("rain-conflict days before/after:", conflicts(T), conflicts(keep))
