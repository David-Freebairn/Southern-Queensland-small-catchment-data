import json, pickle
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import cal_harness as H
R = pickle.load(open("runs_refit.pkl", "rb")); P = json.load(open("refit_parameters.json"))
O = H.observations("new")
COL = {"Burnt": "#257de0", "Incorporated": "#f47230", "Mulch": "#00b894", "Zero till": "#f2a600",
       "Tilled": "#257de0", "Min till": "#f47230"}
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.titlecolor": INK})
for kind, lab, fn in (("ro", "Cumulative runoff (mm)", "cumulative_runoff.png"),
                      ("sm", "Cumulative soil movement (t/ha)", "cumulative_soil_movement.png"),
                      ("ss", "Cumulative suspended sediment (t/ha)", "cumulative_suspended_sediment.png")):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4), dpi=200)
    for ax, site in zip(axes, ["Greenmount", "Greenwood", "Wallumbilla"]):
        for k in [k for k in H.CATS if k[0] == site]:
            o = O[k][kind]; r = R[k]
            if kind == "ro":
                p = r.runoff.reindex(o.index).fillna(0)
            else:
                b, C = (P["sm"]["b"], P["sm"]["K"]) if kind == "sm" else (P["ss"]["bs"], P["ss"]["A"])
                p = H.sed_pred(r, o.index, kind, site, b, C[site]).where(o.notna(), 0)
            oc, pc = o.fillna(0).cumsum(), p.cumsum()
            # draw as continuous series over the measured days (gaps between monitored periods are flat)
            ax.plot(range(len(oc)), oc.values, color=COL[k[1]], lw=2, label=f"{k[1]} observed")
            ax.plot(range(len(pc)), pc.values, color=COL[k[1]], lw=1.4, ls=(0, (4, 2)), label=f"{k[1]} predicted")
            ax.annotate(k[1], (len(oc) - 1, max(oc.iloc[-1], pc.iloc[-1])), xytext=(4, 0), textcoords="offset points",
                        color=INK, fontsize=8, va="center")
        idx = O[[k for k in H.CATS if k[0] == site][0]][kind].index
        ticks = [i for i, d in enumerate(idx) if d.month == 1 and d.day == 1][::2]
        ax.set_xticks(ticks); ax.set_xticklabels([idx[i].year for i in ticks])
        ax.set_title(site, loc="left", fontsize=11, fontweight="bold"); ax.set_ylabel(lab)
        ax.grid(axis="y", color=GRID, lw=0.6); ax.spines[["top", "right"]].set_visible(False)
        ax.margins(x=0.12)
        ax.legend(fontsize=7, frameon=False, loc="upper left")
    fig.text(0.01, 0.005, "Solid = observed, dashed = predicted (refit, Dec 2026). x-axis = measured days only; "
             "Greenmount to end 1986; Wallumbilla series only while a bay of that group was monitored.", color=INK2, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig("out/" + fn); plt.close(fig)
print("ok")
