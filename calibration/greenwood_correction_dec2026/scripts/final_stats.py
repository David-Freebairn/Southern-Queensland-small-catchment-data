"""Final statistics with corrected Greenwood observations: current Watbal2026 runs, shared cover coefficients kept
(SedCoverCoef 0.057, suspended 0.0388), Greenwood K and suspended A rescaled to site P:O = 1."""
import sys, json, pickle
sys.path.insert(0, '/home/claude/joint/scripts')
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import joint_setup as J
R = pickle.load(open('/home/claude/final/runs.pkl', 'rb'))
NK = json.load(open('/home/claude/joint/nokl_params.json'))
B, BS = 0.057, 0.0388
K = {'Greenmount': R[('Greenmount', 'Burnt')]['K'], 'Greenwood': R[('Greenwood', 'Burnt')]['K']}
A = {s: NK[s]['A'] for s in NK}
def r3(x): return x.rolling(3, center=True, min_periods=1).sum()
def nse(o, p): return float(1 - ((o - p) ** 2).sum() / ((o - o.mean()) ** 2).sum())
def pred(k, kind, o):
    d = R[k]; q = d['runoff'].reindex(o.index).fillna(0); cv = d['cover'].reindex(o.index).fillna(0)
    if kind == 'ro': return q
    if kind == 'sm': return pd.Series(np.where(q > 1, 16.52 * np.exp(-B * cv) * J.LS[k[0]] * K[k[0]] * q / 10, 0), index=o.index)
    return pd.Series(np.where(q > 1, A[k[0]] * np.exp(-BS * cv) * q / 100, 0), index=o.index)
old = dict(K=dict(K), A=dict(A))
for kind, P in (('sm', K), ('ss', A)):            # rescale Greenwood only
    o = sum(R[k]['obs'][kind].sum() for k in R if k[0] == 'Greenwood')
    p = sum(pred(k, kind, R[k]['obs'][kind]).sum() for k in R if k[0] == 'Greenwood')
    P['Greenwood'] *= o / p
rows = []
for k in R:
    row = dict(site=k[0], treatment=k[1])
    for kind in ('ro', 'sm', 'ss'):
        o = R[k]['obs'][kind]
        if o is None: continue
        p = pred(k, kind, o); u = {'ro': 'mm', 'sm': 't_ha', 'ss': 't_ha'}[kind]
        row.update({f'{kind}_obs_{u}': o.sum(), f'{kind}_pred_{u}': p.sum(), f'{kind}_PO': p.sum() / o.sum(), f'{kind}_NSE_3day': nse(r3(o), r3(p))})
    o = R[k]['obs']['paw']; p = R[k]['paw'].reindex(o.index); m = o.notna() & p.notna()
    row.update(paw_RMSE_mm=float(np.sqrt(((p - o)[m] ** 2).mean())), paw_bias_mm=float((p - o)[m].mean()))
    rows.append(row)
S = pd.DataFrame(rows).rename(columns=lambda c: c.replace('ro_', 'runoff_').replace('sm_', 'soil_movement_').replace('ss_', 'suspended_'))
S.to_csv('/home/claude/final/fit_statistics.csv', index=False, float_format='%.4g')
json.dump(dict(SedCoverCoef=B, suspended_cover_coef=BS, K=K, A_g_per_L=A, previous=old), open('/home/claude/final/sediment_parameters.json', 'w'), indent=1)
pd.set_option('display.width', 250)
print({k: round(v, 3) for k, v in K.items()}, {k: round(v, 2) for k, v in A.items()})
print(S.round(2).to_string())
# cumulative figures
C = ['#1f77b4', '#d62728', '#2ca02c', '#9467bd']
for kind, lab, fn in (('ro', 'Runoff (mm)', 'cumulative_runoff.png'), ('sm', 'Soil movement (t/ha)', 'cumulative_soil_movement.png'),
                      ('ss', 'Suspended sediment (t/ha)', 'cumulative_suspended_sediment.png')):
    sites = ['Greenmount', 'Greenwood'] + ([] if kind == 'sm' else ['Wallumbilla'])
    fig, ax = plt.subplots(1, len(sites), figsize=(5 * len(sites), 4), dpi=150)
    for a, st in zip(np.atleast_1d(ax), sites):
        for i, k in enumerate([k for k in R if k[0] == st]):
            o = R[k]['obs'][kind]; p = pred(k, kind, o)
            a.plot(o.index, o.cumsum(), color=C[i], lw=1.8, label=f'{k[1]} observed')
            a.plot(p.index, p.cumsum(), color=C[i], lw=1.2, ls='--', label=f'{k[1]} predicted')
        a.set_title(st); a.set_ylabel('Cumulative ' + lab[0].lower() + lab[1:]); a.grid(alpha=.3); a.legend(fontsize=7, frameon=False)
    fig.tight_layout(); fig.savefig('/home/claude/final/' + fn); plt.close(fig)
