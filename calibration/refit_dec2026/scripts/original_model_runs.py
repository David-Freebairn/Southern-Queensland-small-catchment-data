import sys, io, contextlib, pickle, xml.etree.ElementTree as ET
WB = "/tmp/claude-0/-home-claude/899811f9-43bf-52f7-a65b-123414816081/scratchpad/cal/wb_old/"
sys.path.insert(0, WB)
import numpy as np, pandas as pd
from core.soil_xml import read_soil_xml
from core.vege import read_vege
from core.read_p51 import read_p51
from core.run_simulation import _run_daily, _make_vege_fn
D = "/home/claude/southern-queensland-small-catchment-data/"
CLIM = {'Greenmount': 'Greenmount catchment.P51', 'Greenwood': 'Greenwood catchmenr.p51', 'Wallumbilla': 'Wallumbilla catchment.p51'}
OLD_SOIL = {'Greenmount': D + 'greenmount/model_files/Black_earth.soil', 'Greenwood': D + 'greenwood/model_files/Greenwood_Grey_clay.soil',
            'Wallumbilla': D + 'wallumbilla/model_files/Brown_sodosol.soil'}
VEGE = {('Greenmount', 'Burnt'): 'Greenmount_wheat_stubble_burnt', ('Greenmount', 'Incorporated'): 'Greenmount_wheat_stubble_incorporated',
        ('Greenmount', 'Mulch'): 'Greenmount_wheat_stubble_mulch', ('Greenmount', 'Zero till'): 'Greenmount_Wheat_zero_till',
        ('Greenwood', 'Burnt'): 'Greenwood_wheat_stubble_burnt', ('Greenwood', 'Incorporated'): 'Greenwood_wheat_stubble_incorporated',
        ('Greenwood', 'Mulch'): 'Greenwood_wheat_stubble_mulch', ('Greenwood', 'Zero till'): 'Greenwood_Wheat_zero_till',
        ('Wallumbilla', 'Tilled'): 'Wallumbilla_chisel', ('Wallumbilla', 'Min till'): 'Wallumbilla_Minimum_tillage'}
met = {}
for s, f in CLIM.items():
    with contextlib.redirect_stdout(io.StringIO()):
        lat, m = read_p51(WB + 'Climate files/' + f)
    met[s] = m
out = {}
for (s, t), v in VEGE.items():
    po = read_soil_xml(OLD_SOIL[s]); po.amc_mode = 'capped'
    if getattr(po, 'cn_input', None) is not None: po.cn2_bare = po.cn_input
    po.sed_cover_coef = None
    fn = _make_vege_fn(read_vege(WB + 'Vegetation descriptions/Contour bay catchments 2026/' + v + '.vege')); fn._sw_prop_no_stress = 0.2
    r = _run_daily(met[s], po, fn)[0]
    if 'date' in r.columns: r = r.set_index(pd.to_datetime(r['date']))
    e = ET.parse(OLD_SOIL[s]).getroot().find('SoilType').find('SedDelivRatio'); sdr = float(e.text) if e is not None and e.text else 1.0
    out[(s, t)] = pd.DataFrame({"runoff": r.runoff, "sm": r.erosion, "ss": r.erosion * sdr, "pasw": r.pasw}, index=r.index)
    print(s, t, round(r.runoff.sum()), sdr, flush=True)
pickle.dump(out, open("/tmp/claude-0/-home-claude/899811f9-43bf-52f7-a65b-123414816081/scratchpad/old_runs.pkl", "wb"))
