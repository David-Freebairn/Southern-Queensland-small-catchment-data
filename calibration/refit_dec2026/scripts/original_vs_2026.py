import os, sys, pickle, json, importlib, pandas as pd, numpy as np
sys.path.insert(0, "/home/claude/cal"); os.chdir("/home/claude/cal")
import cal_harness as H
F = json.load(open("out/final_sediment_parameters.json"))
def load(mode, path):
    os.environ["NEWOBS"] = path; importlib.reload(H); return H.observations(mode)
OBS = {"v1.0": load("pkg", "/mnt/user-data/outputs/"), "v1.1": load("new", "/mnt/user-data/outputs/")}
OLD = pickle.load(open(sys.argv[1], "rb")); NEW = pickle.load(open("runs_refit.pkl", "rb"))
def pred(model, k, kind, idx):
    if model == "old":
        r = OLD[k]; return r[{"ro": "runoff", "sm": "sm", "ss": "ss"}[kind]].reindex(idx).fillna(0)
    r = NEW[k]
    return r.runoff.reindex(idx).fillna(0) if kind == "ro" else H.sed_pred(r, idx, kind, k[0], F["b" if kind == "sm" else "bs"], F["K" if kind == "sm" else "A"][k[0]]).reindex(idx)
def common(k, kind):
    idx = None
    for O in OBS.values():
        s = O[k][kind]
        if s is None: return None
        ix = s.dropna().index; idx = ix if idx is None else idx.intersection(ix)
    return idx
rows = []
for model in ("old", "new"):
    for data in ("v1.0", "v1.1"):
        row = dict(model="original" if model == "old" else "2026", data=data)
        for kind in ("ro", "sm", "ss"):
            od, pdd, o3, p3, so, sp = [], [], [], [], 0, 0
            for k in H.CATS:
                idx = common(k, kind)
                if idx is None or len(idx) == 0: continue
                o = OBS[data][k][kind].reindex(idx); p = pred(model, k, kind, idx)
                od.append(o.values); pdd.append(p.values); so += o.sum(); sp += p.sum()
                full = pd.Series(1, index=idx).reindex(pd.date_range(idx.min(), idx.max())).notna()
                oo, pp = o.reindex(full.index).fillna(0), p.reindex(full.index).fillna(0)
                ok = full & full.shift(1, fill_value=True) & full.shift(-1, fill_value=True)
                o3.append(H.r3(oo)[ok].values); p3.append(H.r3(pp)[ok].values)
            row[f"{kind}_PO"] = sp / so
            row[f"{kind}_NSE_daily"] = H.nse(np.concatenate(od), np.concatenate(pdd))
            row[f"{kind}_NSE_3day"] = H.nse(np.concatenate(o3), np.concatenate(p3))
        # PAW (observations identical in both data versions)
        se = n = 0
        for k in H.CATS:
            ob = OBS["v1.1"][k]["paw"]; r = OLD[k] if model == "old" else NEW[k]
            p = (r.pasw if model == "old" else r.paw).reindex(ob.index); m = ob.notna() & p.notna()
            se += ((p - ob)[m] ** 2).sum(); n += m.sum()
        row["PAW_RMSE_mm"] = (se / n) ** 0.5
        rows.append(row)
T = pd.DataFrame(rows); pd.set_option("display.width", 250)
print(T.round(3).to_string(index=False))
T.to_csv(sys.argv[2], index=False)
