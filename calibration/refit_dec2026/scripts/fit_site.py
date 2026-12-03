"""Per-site refit of the entered CN (tilled; zero-till keeps its file offset) and Cona on the Dec 2026 observations.
For each trial Cona, CN is solved so the site's cumulative runoff P:O = 1; Cona minimises the site's pooled PAW RMSE
(as nokl_fit.py). Usage: python fit_site.py <Site>"""
import sys, json, time
import numpy as np
from scipy.optimize import brentq, minimize_scalar
import cal_harness as H

SITE = sys.argv[1]
O = H.observations("new")
cats = [k for k in H.CATS if k[0] == SITE]
log = open(f"fit_{SITE}.log", "w")


def stats(cn, cona):
    so = sp = 0.0; se = 0.0; n = 0
    for k in cats:
        r = H.run(*k, cn=cn, cona=cona)[0]; o = O[k]
        so += o["ro"].sum(); sp += r.runoff.reindex(o["ro"].index).fillna(0).sum()
        rm, b, m = H.paw_stats(r, o["paw"]); se += rm ** 2 * m; n += m
    return sp / so, float(np.sqrt(se / n))


def cn_for(cona):
    return brentq(lambda c: stats(c, cona)[0] - 1.0, 55.0, 97.0, xtol=0.02)


trials = {}


def obj(cona):
    try:
        cn = cn_for(cona)
    except ValueError:
        print(f"cona {cona:.3f}: no CN gives P:O = 1", file=log, flush=True)
        return 1e3 + cona
    po, rm = stats(cn, cona)
    trials[round(cona, 4)] = (cn, rm)
    print(f"cona {cona:.3f} cn {cn:.2f} P:O {po:.3f} PAW RMSE {rm:.2f}", file=log, flush=True)
    return rm


t0 = time.time()
res = minimize_scalar(obj, bounds=(3.0, 11.0), method="bounded", options=dict(xatol=0.05))
cona = float(res.x); cn = cn_for(cona)
json.dump(dict(site=SITE, cn_tilled=cn, cona=cona, paw_rmse=float(res.fun), secs=time.time() - t0,
               trials={str(k): v for k, v in trials.items()}), open(f"fit_{SITE}.json", "w"), indent=1)
print("done", SITE, cn, cona, res.fun, file=log, flush=True)
