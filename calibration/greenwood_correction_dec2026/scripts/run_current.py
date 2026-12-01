"""Run the current Watbal2026 (main) soil and vege files for the ten contour bay catchments."""
import sys, io, contextlib, pickle
sys.path.insert(0, '/home/claude/joint/scripts'); sys.path.insert(0, '/home/claude/Watbal2026')
import numpy as np, pandas as pd
import joint_setup as J
sys.path.insert(0, '/home/claude/southern-queensland-small-catchment-data/calibration/paper_2026/scripts')
from paper_runs_meta import CLIM, NEW_SOIL, VEGE, W
from core.soil_xml import read_soil_xml
from core.vege import read_vege
from core.read_p51 import read_p51
from core.run_simulation import _run_daily, _make_vege_fn
met = {}
for s, f in CLIM.items():
    with contextlib.redirect_stdout(io.StringIO()):
        met[s] = read_p51(W + 'Climate files/' + f)[1]
out = {}
for k in J.CATS:
    s, t = k['site'], k['name']; zt = (t == 'Zero till') and s != 'Wallumbilla'
    p = read_soil_xml(W + 'Soils/' + NEW_SOIL[(s, zt)])
    fn = _make_vege_fn(read_vege(W + 'Vegetation descriptions/Contour bay catchments 2026/' + VEGE[(s, t)] + '.vege'))
    r = _run_daily(met[s], p, fn)[0]
    if 'date' in r.columns: r = r.set_index(pd.to_datetime(r['date']))
    tot = np.array([fn(int(d.dayofyear))[1] for d in r.index]) * 100
    out[(s, t)] = dict(runoff=r.runoff, erosion=r.erosion, paw=r.pasw, cover=pd.Series(np.minimum(tot, 100), index=r.index),
                       K=p.musle_k, b=p.sed_cover_coef, cn=p.cn_input, cona=p.cona,
                       obs=dict(ro=k['ro'], sm=k.get('sm_win'), ss=k['ss_win'], paw=k['paw_obs']))
    o = k['ro']; print(s, t, 'K', p.musle_k, 'b', p.sed_cover_coef, 'runoff P:O %.2f' % (r.runoff.reindex(o.index).sum() / o.sum()), flush=True)
pickle.dump(out, open('/home/claude/final/runs.pkl', 'wb'))
