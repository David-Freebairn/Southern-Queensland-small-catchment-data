import json, re, shutil, os
import numpy as np, pandas as pd
import cal_harness as H
P = json.load(open("refit_parameters.json")); W = H.W
os.makedirs("out/Soils", exist_ok=True)
B = round(P["sm"]["b"], 3)
new = {}
for (site, zt), f in H.SOIL.items():
    s = open(W + "Soils/" + f, encoding="utf-8").read()
    base = H.soil(site, False).cn_input; off = H.soil(site, True).cn_input - base if zt else 0.0
    cn = round(P["cn_cona"][site]["cn_tilled"], 1) + round(off, 1)
    cona = round(P["cn_cona"][site]["cona"], 2); K = round(P["sm"]["K"][site], 3)
    def sub(tag, v, s):
        return re.sub(rf"(<{tag}[^>]*>)[^<]*", lambda m: m.group(1) + str(v), s, count=1)
    s = sub("RunoffCurveNumber", f"{cn:.1f}", s); s = sub("Stage2SoilEvap_Cona", f"{cona:.2f}", s)
    s = sub("USLE_K", f"{K:.3f}", s); s = sub("SedCoverCoef", f"{B:.3f}", s)
    open("out/Soils/" + f, "w", encoding="utf-8").write(s)
    new[f] = dict(CN=cn, Cona=cona, K=K, SedCoverCoef=B)
json.dump(new, open("out/soil_file_values.json", "w"), indent=1)
# check runoff P:O with rounded values
O = H.observations("new")
for site in ["Greenmount", "Greenwood", "Wallumbilla"]:
    cn = round(P["cn_cona"][site]["cn_tilled"], 1); cona = round(P["cn_cona"][site]["cona"], 2)
    so = sp = 0
    for k in [k for k in H.CATS if k[0] == site]:
        r = H.run(*k, cn=cn, cona=cona)[0]; so += O[k]["ro"].sum(); sp += r.runoff.reindex(O[k]["ro"].index).fillna(0).sum()
    print(site, "rounded runoff P:O %.3f" % (sp / so))
print(json.dumps(new, indent=0))
