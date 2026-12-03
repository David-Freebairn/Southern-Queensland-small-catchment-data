"""Run current (1 Dec 2026) parameters against package and new observations."""
import json, pickle, time, sys
import numpy as np, pandas as pd
import cal_harness as H
K = {"Greenmount": 0.45, "Greenwood": 0.5371645, "Wallumbilla": 0.259}
A = {"Greenmount": 9.1769, "Greenwood": 10.8119, "Wallumbilla": 13.8727}
B, BS = 0.057, 0.0388
t0 = time.time(); runs = {}
for k in H.CATS:
    runs[k] = H.run(*k)[0]
print('run secs', round(time.time() - t0, 1), flush=True)
pickle.dump(runs, open('runs_current.pkl', 'wb'))
rows = []
for mode in ['pkg', 'new']:
    O = H.observations(mode)
    for k in H.CATS:
        o = O[k]; r = runs[k]; row = dict(obs=mode, site=k[0], treatment=k[1])
        ro_p = r.runoff.reindex(o['ro'].index).fillna(0)
        row.update(zip(['ro_obs', 'ro_pred', 'ro_PO', 'ro_NSE3'], H.series_stats(o['ro'], ro_p)))
        for kind, b, c in (('sm', B, K), ('ss', BS, A)):
            if o[kind] is None or (kind == 'sm' and mode == 'pkg' and k[0] == 'Wallumbilla'):
                continue
            p = H.sed_pred(r, o[kind].index, kind, k[0], b, c[k[0]])
            row.update(zip([f'{kind}_obs', f'{kind}_pred', f'{kind}_PO', f'{kind}_NSE3'], H.series_stats(o[kind], p)))
        row.update(zip(['paw_rmse', 'paw_bias', 'paw_n'], H.paw_stats(r, o['paw'])))
        rows.append(row)
S = pd.DataFrame(rows); S.to_csv('stats_current_params.csv', index=False)
pd.set_option('display.width', 250)
print(S.round(2).to_string())
