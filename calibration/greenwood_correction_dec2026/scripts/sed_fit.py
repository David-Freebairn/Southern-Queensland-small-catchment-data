"""Sediment refit on the current model runs with corrected Greenwood observations.
Soil movement: 16.52 exp(-b cover%) LS K P Q/10 (Q > 1 mm); shared b, K per site (Greenmount, Greenwood).
Suspended: A exp(-bs cover%) Q/100 (Q > 1 mm); shared bs, A per site.
Objective as joint_sed.py: sum of log(P:O)^2 over catchments + 0.25 (1 - pooled 3-day NSE);
then K and A rescaled so each site's P:O = 1 (as in the no-kl refit)."""
import sys, json, pickle
sys.path.insert(0, '/home/claude/joint/scripts')
import numpy as np, pandas as pd
from scipy.optimize import differential_evolution, minimize
import joint_setup as J
R = pickle.load(open('/home/claude/final/runs.pkl', 'rb'))
NK = json.load(open('/home/claude/joint/nokl_params.json'))
def r3(x): return x.rolling(3, center=True, min_periods=1).sum()
def nse(o, p): return float(1 - ((o - p) ** 2).sum() / ((o - o.mean()) ** 2).sum())
def pred(k, kind, b, c):
    d = R[k]; o = d['obs'][kind]; q = d['runoff'].reindex(o.index).fillna(0); cv = d['cover'].reindex(o.index).fillna(0)
    if kind == 'sm': return pd.Series(np.where(q > 1, 16.52 * np.exp(-b * cv) * J.LS[k[0]] * c * q / 10, 0), index=o.index)
    return pd.Series(np.where(q > 1, c * np.exp(-b * cv) * q / 100, 0), index=o.index)
def stats(kind, b, C):
    keys = [k for k in R if R[k]['obs'][kind] is not None]; rows = []; O3 = []; P3 = []
    for k in keys:
        o = R[k]['obs'][kind]; p = pred(k, kind, b, C[k[0]])
        rows.append(dict(site=k[0], treatment=k[1], obs=o.sum(), pred=p.sum(), PO=p.sum() / o.sum(), NSE3=nse(r3(o), r3(p))))
        O3.append(r3(o)); P3.append(r3(p))
    return pd.DataFrame(rows), nse(pd.concat(O3).reset_index(drop=True), pd.concat(P3).reset_index(drop=True))
def fit(kind, sites, b0):
    def obj(x):
        C = dict(zip(sites, np.exp(x[1:]))); s, n = stats(kind, x[0], C)
        return float((np.log(s.PO) ** 2).sum() + 0.25 * (1 - n))
    bounds = [(0.0, 0.12)] + [(np.log(0.01), np.log(50))] * len(sites)
    m = differential_evolution(obj, bounds, seed=1, tol=1e-7, maxiter=200, polish=True)
    b = m.x[0]; C = dict(zip(sites, np.exp(m.x[1:])))
    s, _ = stats(kind, b, C)                         # rescale per site to P:O = 1
    for st in sites:
        x = s[s.site == st]; C[st] *= x.obs.sum() / x.pred.sum()
    s, n = stats(kind, b, C)
    return b, C, s, n
out = {}
cur_sm = stats('sm', 0.057, {'Greenmount': R[('Greenmount', 'Burnt')]['K'], 'Greenwood': R[('Greenwood', 'Burnt')]['K']})
cur_ss = stats('ss', 0.0388, {s: NK[s]['A'] for s in NK})
b, K, s, n = fit('sm', ['Greenmount', 'Greenwood'], 0.057)
bs, A, ss, ns = fit('ss', ['Greenmount', 'Greenwood', 'Wallumbilla'], 0.0388)
pd.set_option('display.width', 200)
print('CURRENT params, corrected obs: SM'); print(cur_sm[0].round(2), 'pooled NSE3 %.2f' % cur_sm[1])
print('CURRENT params, corrected obs: SS'); print(cur_ss[0].round(2), 'pooled NSE3 %.2f' % cur_ss[1])
print('REFIT SM b %.4f K %s NSE3 %.2f' % (b, {k: round(v, 3) for k, v in K.items()}, n)); print(s.round(2))
print('REFIT SS bs %.4f A %s NSE3 %.2f' % (bs, {k: round(v, 2) for k, v in A.items()}, ns)); print(ss.round(2))
json.dump(dict(sm=dict(b=b, K=K, nse3=n, cats=s.to_dict('records')), ss=dict(b=bs, A=A, nse3=ns, cats=ss.to_dict('records')),
               current_sm=cur_sm[0].to_dict('records'), current_ss=cur_ss[0].to_dict('records')),
          open('/home/claude/final/sed_fit.json', 'w'), default=float, indent=1)
