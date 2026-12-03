"""Five largest event-level outliers per site and variable (refit, Dec 2026).
Observed = event-sheet totals booked to the event's day(s); predicted = model over the same days plus the day
either side when no other event is booked there (timing tolerance, as the 3-day statistics)."""
import json, pickle, io
import numpy as np, pandas as pd
import cal_harness as H
R = pickle.load(open("runs_refit.pkl", "rb")); F = json.load(open("out/final_sediment_parameters.json"))
O = H.observations("new")
NEW = H.NEW
gm = pd.read_csv(NEW + "Greenmount_events_runoff_sediment_regenerated.csv", parse_dates=["date"])
wb = pd.read_csv(NEW + "Wallumbilla_daily_runoff_sediment_regenerated.csv", parse_dates=["date"])
gw = H._gw_sim(NEW + "Greenwood_runoff_sediment_regenerated.sim")
ev = {}   # (site, date) -> code
for d, c in gm[gm.event_code.fillna("") != ""][["date", "event_code"]].values: ev[("Greenmount", d)] = c
for d, c in wb[wb.event_code.fillna("") != ""][["date", "event_code"]].values: ev[("Wallumbilla", d)] = c
for d, c in gw.Event_code.dropna().items(): ev[("Greenwood", d)] = c
rows = []
for k in H.CATS:
    site, t = k; o = O[k]; r = R[k]
    pred = {"ro": r.runoff, "sm": H.sed_pred(r, r.index, "sm", site, F["b"], F["K"][site]),
            "ss": H.sed_pred(r, r.index, "ss", site, F["bs"], F["A"][site])}
    days = {d: c for (s, d), c in ev.items() if s == site and d in o["ro"].index}
    codes = {}
    for d, c in days.items():
        codes.setdefault(c, []).append(d)
    for c, ds in codes.items():
        win = set(ds)
        for d in ds:
            for e in (d - pd.Timedelta(days=1), d + pd.Timedelta(days=1)):
                if (site, e) not in ev:
                    win.add(e)
        win = sorted(win)
        for kind, name in (("ro", "runoff (mm)"), ("sm", "soil movement (t/ha)"), ("ss", "suspended (t/ha)")):
            ob = o[kind].reindex(ds)
            if ob.isna().all():
                continue
            obs = ob.sum(); pr = pred[kind].reindex(win).fillna(0).sum()
            if obs == 0 and pr == 0:
                continue
            rows.append(dict(site=site, event=c.replace("+", "/"), date=min(ds).date(), treatment=t, variable=name,
                             observed=obs, predicted=pr, error=pr - obs))
E = pd.DataFrame(rows)
E["abs_error"] = E.error.abs()
top = (E.sort_values("abs_error", ascending=False).groupby(["site", "variable"], sort=False).head(5)
       .sort_values(["site", "variable", "abs_error"], ascending=[True, True, False]))
top["P:O"] = np.where(top.observed > 0, top.predicted / top.observed, np.nan)
cols = ["site", "variable", "event", "date", "treatment", "observed", "predicted", "error", "P:O"]
top[cols].to_csv("out/event_outliers_top5.csv", index=False, float_format="%.3g")
E.drop(columns="abs_error").to_csv("out/event_obs_pred_all.csv", index=False, float_format="%.4g")
pd.set_option("display.width", 220)
print(top[cols].round(2).to_string(index=False))
