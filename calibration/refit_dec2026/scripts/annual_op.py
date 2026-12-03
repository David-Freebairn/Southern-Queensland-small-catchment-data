"""Annual observed vs predicted (refit, Dec 2026): runoff, soil movement, suspended sediment, three sites."""
import json, pickle
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import cal_harness as H
R = pickle.load(open("runs_refit.pkl", "rb")); F = json.load(open("out/final_sediment_parameters.json"))
O = H.observations("new")
rows = []
for k in H.CATS:
    site, t = k; o = O[k]; r = R[k]
    preds = {"ro": r.runoff.reindex(o["ro"].index).fillna(0),
             "sm": H.sed_pred(r, o["sm"].index, "sm", site, F["b"], F["K"][site]),
             "ss": H.sed_pred(r, o["ss"].index, "ss", site, F["bs"], F["A"][site])}
    for kind, p in preds.items():
        ob = o[kind]; kn = ob.notna()
        g = pd.DataFrame({"obs": ob[kn], "pred": p[kn]})
        for y, x in g.groupby(g.index.year):
            rows.append(dict(site=site, treatment=t, year=y, var=kind, obs=x.obs.sum(), pred=x.pred.sum(), days=len(x)))
A = pd.DataFrame(rows)
A = A[A.days >= 60]                                   # drop years with under ~2 months monitored
A.to_csv("out/annual_obs_pred.csv", index=False, float_format="%.4g")
COL = {"Greenmount": "#257de0", "Greenwood": "#f47230", "Wallumbilla": "#00b894"}
MK = {"Burnt": "o", "Incorporated": "s", "Mulch": "^", "Zero till": "D", "Tilled": "o", "Min till": "D"}
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#cccccc",
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
fig, axes = plt.subplots(1, 3, figsize=(15, 5.2), dpi=200)
spec = [("ro", "Annual runoff (mm)", False), ("sm", "Annual soil movement (t/ha)", True), ("ss", "Annual suspended sediment (t/ha)", True)]
stats = []
for ax, (kind, lab, log) in zip(axes, spec):
    d = A[A["var"] == kind]
    if log:
        n0 = ((d.obs <= 0) | (d.pred <= 0)).sum(); dp = d[(d.obs > 0) & (d.pred > 0)]
    else:
        n0 = 0; dp = d
    for site in COL:
        for t in MK:
            x = dp[(dp.site == site) & (dp.treatment == t)]
            if len(x):
                ax.scatter(x.obs, x.pred, s=26, marker=MK[t], color=COL[site], edgecolor="white", linewidth=0.6, alpha=0.9, zorder=3)
    lo = max(min(dp.obs.min(), dp.pred.min()) * 0.7, 0.005) if log else 0
    hi = max(dp.obs.max(), dp.pred.max()) * (1.4 if log else 1.06)
    ax.plot([lo, hi], [lo, hi], color="#9a9a9a", lw=1, zorder=1)
    if log:
        ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(lo, hi); ax.set_ylim(lo, hi); ax.set_aspect("equal")
    ax.set_xlabel("Observed"); ax.set_ylabel("Predicted"); ax.set_title(lab, loc="left", fontsize=11, fontweight="bold", color=INK)
    ax.grid(color=GRID, lw=0.6, zorder=0); ax.spines[["top", "right"]].set_visible(False)
    txt = []
    for site in COL:
        x = d[d.site == site]
        if len(x):
            r2 = np.corrcoef(x.obs, x.pred)[0, 1] ** 2
            txt.append(f"{site}: n {len(x)}, P:O {x.pred.sum() / x.obs.sum():.2f}, R² {r2:.2f}")
            stats.append(dict(var=kind, site=site, n=len(x), PO=x.pred.sum() / x.obs.sum(), R2=r2, NSE=H.nse(x.obs, x.pred)))
    r2 = np.corrcoef(d.obs, d.pred)[0, 1] ** 2
    txt.append(f"All: n {len(d)}, P:O {d.pred.sum() / d.obs.sum():.2f}, R² {r2:.2f}, NSE {H.nse(d.obs, d.pred):.2f}")
    stats.append(dict(var=kind, site="All", n=len(d), PO=d.pred.sum() / d.obs.sum(), R2=r2, NSE=H.nse(d.obs, d.pred)))
    if n0:
        txt.append(f"({n0} years with a zero not shown on log axes)")
    ax.text(0.03, 0.97, "\n".join(txt), transform=ax.transAxes, va="top", fontsize=7.3, color=INK,
            bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=GRID))
from matplotlib.lines import Line2D
h = [Line2D([], [], marker="o", ls="", color=c, label=s) for s, c in COL.items()]
h += [Line2D([], [], marker=m, ls="", color="#8a8a8a", label=t) for t, m in
      [("Burnt / Tilled", "o"), ("Incorporated", "s"), ("Mulch", "^"), ("Zero till / Min till", "D")]]
fig.legend(handles=h, loc="lower center", ncol=7, frameon=False, fontsize=8.5)
fig.text(0.01, 0.005, "Watbal2026 refit (Dec 2026) on event-sheet data. One point per treatment-year (calendar year, monitored days only; "
         "years with < 60 monitored days omitted). Greenmount to end 1986; soil movement at Wallumbilla from the event sheets. Grey line 1:1.",
         color=INK2, fontsize=7.3)
fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig("out/annual_obs_vs_pred.png")
S = pd.DataFrame(stats); S.to_csv("out/annual_obs_pred_stats.csv", index=False, float_format="%.3f")
print(S.round(2).to_string())
