"""Runs with the refitted CN and Cona, then the sediment refit and final statistics (Dec 2026 observations).
Soil movement: 16.52·exp(−b·cover%)·LS·K·Q/10 (Q > 1 mm); shared b, K per site (now incl. Wallumbilla).
Suspended:     A·exp(−bs·cover%)·Q/100 (Q > 1 mm); shared bs, A per site.
Objective as sed_fit.py: sum of log(P:O)² over catchments + 0.25·(1 − pooled 3-day NSE); then K and A rescaled so each
site's P:O = 1. Also: previous parameters (1 Dec 2026) on the new observations, for comparison."""
import json, pickle
import numpy as np, pandas as pd
from scipy.optimize import differential_evolution
import cal_harness as H

FIT = {s: json.load(open(f"fit_{s}.json")) for s in ["Greenmount", "Greenwood", "Wallumbilla"]}
O = H.observations("new")
runs = {}
for k in H.CATS:
    runs[k] = H.run(*k, cn=FIT[k[0]]["cn_tilled"], cona=FIT[k[0]]["cona"])[0]
pickle.dump(runs, open("runs_refit.pkl", "wb"))
runs_prev = pickle.load(open("runs_current.pkl", "rb"))
SITES = ["Greenmount", "Greenwood", "Wallumbilla"]


def sstats(R, kind, b, C):
    rows, O3, P3 = [], [], []
    for k in H.CATS:
        o = O[k][kind]
        if o is None or k[0] not in C:
            continue
        p = H.sed_pred(R[k], o.index, kind, k[0], b, C[k[0]])
        ob, pr, po, n3 = H.series_stats(o, p)
        rows.append(dict(site=k[0], treatment=k[1], obs=ob, pred=pr, PO=po, NSE3=n3))
        kn = o.notna(); full = kn & kn.shift(1, fill_value=True) & kn.shift(-1, fill_value=True)
        O3.append(H.r3(o.fillna(0))[full]); P3.append(H.r3(p.where(kn, 0))[full])
    return pd.DataFrame(rows), H.nse(pd.concat(O3).values, pd.concat(P3).values)


def fit(R, kind, sites):
    def obj(x):
        s, n = sstats(R, kind, x[0], dict(zip(sites, np.exp(x[1:]))))
        return float((np.log(s.PO) ** 2).sum() + 0.25 * (1 - n))
    m = differential_evolution(obj, [(0.0, 0.12)] + [(np.log(0.01), np.log(50))] * len(sites), seed=1, tol=1e-7,
                               maxiter=200, polish=True)
    b = float(m.x[0]); C = dict(zip(sites, np.exp(m.x[1:])))
    s, _ = sstats(R, kind, b, C)
    for st in sites:
        x = s[s.site == st]; C[st] = float(C[st] * x.obs.sum() / x.pred.sum())
    s, n = sstats(R, kind, b, C)
    return b, C, s, n


PREV = dict(b=0.057, bs=0.0388, K={"Greenmount": 0.45, "Greenwood": 0.5371645, "Wallumbilla": 0.259},
            A={"Greenmount": 9.1769, "Greenwood": 10.8119, "Wallumbilla": 13.8727})
b, K, s_sm, n_sm = fit(runs, "sm", SITES)
bs, A, s_ss, n_ss = fit(runs, "ss", SITES)
# check: soil movement b fitted on Greenmount + Greenwood only (as before), for comparison
b2, K2, s2, n2 = fit(runs, "sm", ["Greenmount", "Greenwood"])
json.dump(dict(cn_cona=FIT, sm=dict(b=b, K=K, pooled_nse3=n_sm), ss=dict(bs=bs, A=A, pooled_nse3=n_ss),
               sm_gm_gw_only=dict(b=b2, K=K2, pooled_nse3=n2), previous=PREV),
          open("refit_parameters.json", "w"), indent=1, default=float)


def table(R, cn_label, b, K, bs, A):
    rows = []
    for k in H.CATS:
        o = O[k]; r = R[k]; row = dict(set=cn_label, site=k[0], treatment=k[1])
        row.update(zip(["runoff_obs", "runoff_pred", "runoff_PO", "runoff_NSE3"],
                       H.series_stats(o["ro"], r.runoff.reindex(o["ro"].index).fillna(0))))
        for kind, bb, C, nm in (("sm", b, K, "soil_movement"), ("ss", bs, A, "suspended")):
            if o[kind] is None:
                continue
            p = H.sed_pred(r, o[kind].index, kind, k[0], bb, C[k[0]])
            row.update(zip([f"{nm}_obs", f"{nm}_pred", f"{nm}_PO", f"{nm}_NSE3"], H.series_stats(o[kind], p)))
        row.update(zip(["paw_RMSE", "paw_bias", "paw_n"], H.paw_stats(r, o["paw"])))
        rows.append(row)
    return pd.DataFrame(rows)


T = pd.concat([table(runs_prev, "previous (1 Dec)", PREV["b"], PREV["K"], PREV["bs"], PREV["A"]),
               table(runs, "refit (Dec obs)", b, K, bs, A)])
T.to_csv("fit_statistics_refit.csv", index=False, float_format="%.4g")


def pooled(R, label, b, K, bs, A):
    out = []
    for site in SITES + ["All"]:
        ks = [k for k in H.CATS if site in (k[0], "All")]
        row = dict(set=label, site=site)
        oo = pd.concat([O[k]["ro"] for k in ks]).values
        pp = pd.concat([R[k].runoff.reindex(O[k]["ro"].index).fillna(0) for k in ks]).values
        row["runoff_PO"] = pp.sum() / oo.sum()
        row["runoff_NSE3"] = H.nse(pd.concat([H.r3(O[k]["ro"]) for k in ks]).values,
                                   pd.concat([H.r3(R[k].runoff.reindex(O[k]["ro"].index).fillna(0)) for k in ks]).values)
        for kind, bb, C, nm in (("sm", b, K, "soil_movement"), ("ss", bs, A, "suspended")):
            kk = [k for k in ks if O[k][kind] is not None]
            if not kk:
                continue
            ob = sum(O[k][kind].sum() for k in kk)
            pr = sum(H.sed_pred(R[k], O[k][kind].index, kind, k[0], bb, C[k[0]])[O[k][kind].notna()].sum() for k in kk)
            row[f"{nm}_PO"] = pr / ob
        se = n = 0
        for k in ks:
            rm, _, m = H.paw_stats(R[k], O[k]["paw"]); se += rm ** 2 * m; n += m
        row["paw_RMSE"] = (se / n) ** 0.5
        out.append(row)
    return pd.DataFrame(out)


P = pd.concat([pooled(runs_prev, "previous (1 Dec)", PREV["b"], PREV["K"], PREV["bs"], PREV["A"]),
               pooled(runs, "refit (Dec obs)", b, K, bs, A)])
P.to_csv("fit_statistics_refit_pooled.csv", index=False, float_format="%.4g")
pd.set_option("display.width", 250)
print("CN/Cona:", {s: (round(FIT[s]["cn_tilled"], 2), round(FIT[s]["cona"], 2)) for s in SITES})
print("SM b %.4f K %s NSE3 %.3f | GM+GW only b %.4f" % (b, {k: round(v, 3) for k, v in K.items()}, n_sm, b2))
print("SS bs %.4f A %s NSE3 %.3f" % (bs, {k: round(v, 2) for k, v in A.items()}, n_ss))
print(T.round(2).to_string()); print(P.round(3).to_string())
