"""Rainfall intensity (I30 from the event sheets) in the sediment equations (Dec 2026, for fun).
Soil movement = 16.52 exp(-b cover) LS K Q/10 * (I30/25)^c ; suspended = A exp(-bs cover) Q/100 * (I30/25)^d.
Days without an I30 (no sheet, or not recorded) take factor 1. c, d shared by sites; refit b, K (and bs, A) as before."""
import io, pickle, json, re, numpy as np, pandas as pd
from scipy.optimize import differential_evolution
import cal_harness as H
S = "/tmp/claude-0/-home-claude/899811f9-43bf-52f7-a65b-123414816081/scratchpad/"
I = pd.read_csv(S + "i30.csv"); I["I30"] = pd.to_numeric(I.I30, errors="coerce")
i30 = {(r.site, r.code): r.I30 for r in I.itertuples() if pd.notna(r.I30)}
OUT = "/mnt/user-data/outputs/"
# event codes per (site, treatment, date)
codes = {}
for site, f in [("Greenmount", "Greenmount_events_runoff_sediment_regenerated.csv"), ("Wallumbilla", "Wallumbilla_daily_runoff_sediment_regenerated.csv")]:
    d = pd.read_csv(OUT + f, parse_dates=["date"]); d = d[d.event_code.notna()]
    for r in d.itertuples(): codes[(site, r.treatment, r.date)] = r.event_code
txt = open(OUT + "Greenwood_runoff_sediment_regenerated.sim", encoding="latin-1").read().splitlines()
body = [l for l in txt if not l.startswith("//")][1:]
g = pd.read_csv(io.StringIO("\n".join(body))); g["Date"] = pd.to_datetime(g.Date, dayfirst=True)
TRG = {"Burnt": "Burnt", "Incorporated": "Incorp", "Mulch": "Mulch", "Zero till": "Zero_till"}
for r in g[g.Event_code.notna()].itertuples():
    for t in TRG: codes[("Greenwood", t, r.Date)] = r.Event_code
def i30_for(site, code):
    v = [i30.get((site, c)) for c in re.split(r"[+/]", str(code))]
    v = [x for x in v if x is not None]
    if not v:  # G47A etc: strip letter
        v = [i30.get((site, re.sub(r"[A-Z]$", "", c))) for c in re.split(r"[+/]", str(code))]; v = [x for x in v if x is not None]
    return max(v) if v else np.nan
O = H.observations("new"); R = pickle.load(open("runs_refit.pkl", "rb"))
IR = 25.0
FAC = {}
for k in H.CATS:
    idx = O[k]["ro"].index
    FAC[k] = pd.Series([i30_for(k[0], codes[(k[0], k[1], d)]) if (k[0], k[1], d) in codes else np.nan for d in idx], index=idx)
cov = {kind: np.mean([FAC[k].reindex(O[k][kind].dropna()[O[k][kind].dropna() > 0].index).notna().mean() for k in H.CATS if O[k][kind] is not None]) for kind in ("sm", "ss")}
print("share of observed sediment days with an I30:", {k: round(v, 2) for k, v in cov.items()})
SITES = ["Greenmount", "Greenwood", "Wallumbilla"]
def pred(k, kind, b, C, e):
    o = O[k][kind]; p = H.sed_pred(R[k], o.index, kind, k[0], b, C[k[0]])
    f = (FAC[k].reindex(o.index) / IR) ** e
    return p * f.fillna(1.0)
def stats(kind, b, C, e):
    rows, O3, P3, OD, PD = [], [], [], [], []
    for k in H.CATS:
        o = O[k][kind]
        if o is None: continue
        p = pred(k, kind, b, C, e); kn = o.notna()
        rows.append(dict(site=k[0], treatment=k[1], obs=o[kn].sum(), pred=p[kn].sum()))
        full = kn & kn.shift(1, fill_value=True) & kn.shift(-1, fill_value=True)
        O3.append(H.r3(o.fillna(0))[full]); P3.append(H.r3(p.where(kn, 0))[full]); OD.append(o[kn]); PD.append(p[kn])
    s = pd.DataFrame(rows).groupby("site")[["obs", "pred"]].sum(); s["PO"] = s.pred / s.obs
    od, pdd = pd.concat(OD), pd.concat(PD); m = (od > 0.05) & (pdd > 0.05)
    return s, H.nse(pd.concat(O3).values, pd.concat(P3).values), H.nse(od.values, pdd.values), float(np.log(od[m] / pdd[m]).std())
def fit(kind, use_e):
    def obj(x):
        e = x[1] if use_e else 0.0; C = dict(zip(SITES, np.exp(x[2:] if use_e else x[1:])))
        s, n3, _, _ = stats(kind, x[0], C, e)
        return float((np.log(s.PO) ** 2).sum() + 0.25 * (1 - n3))
    bounds = [(0.0, 0.12)] + ([(-1.0, 3.0)] if use_e else []) + [(np.log(0.005), np.log(80))] * 3
    m = differential_evolution(obj, bounds, seed=1, tol=1e-7, maxiter=200, polish=True)
    b = m.x[0]; e = m.x[1] if use_e else 0.0; C = dict(zip(SITES, np.exp(m.x[2:] if use_e else m.x[1:])))
    s, *_ = stats(kind, b, C, e)
    C = {st: C[st] / s.PO[st] for st in SITES}
    s, n3, nd, sd = stats(kind, b, C, e)
    return dict(b=b, exp=e, C=C, NSE3=n3, NSE_daily=nd, log_err_sd=sd)
if __name__ == '__main__':
  res = {}
  for kind in ("sm", "ss"):
    for use_e in (False, True):
      res[(kind, use_e)] = fit(kind, use_e)
      r = res[(kind, use_e)]
      print(kind, "with I30" if use_e else "no I30  ", "b %.4f exp %.3f" % (r["b"], r["exp"]), {s: round(v, 3) for s, v in r["C"].items()},
              "NSE daily %.3f 3-day %.3f log-error SD %.2f" % (r["NSE_daily"], r["NSE3"], r["log_err_sd"]), flush=True)
  pickle.dump(dict(res=res, FAC=FAC), open(S + "intensity_res.pkl", "wb"))
