import json, pickle, re
import numpy as np, pandas as pd
import cal_harness as H
R = pickle.load(open("runs_refit.pkl", "rb")); P = json.load(open("refit_parameters.json")); O = H.observations("new")
B, BS = 0.060, 0.038
K, A = {}, {}
for site in ["Greenmount", "Greenwood", "Wallumbilla"]:
    ks = [k for k in H.CATS if k[0] == site]
    for kind, b, C, c0 in (("sm", B, K, P["sm"]["K"][site]), ("ss", BS, A, P["ss"]["A"][site])):
        ob = sum(O[k][kind].sum() for k in ks)
        pr = sum(H.sed_pred(R[k], O[k][kind].index, kind, site, b, c0)[O[k][kind].notna()].sum() for k in ks)
        C[site] = round(c0 * ob / pr, 3 if kind == "sm" else 2)
for f in H.SOIL.values():
    site = f.split("_")[0]; s = open("out/Soils/" + f, encoding="utf-8").read()
    s = re.sub(r"(<USLE_K[^>]*>)[^<]*", lambda m: m.group(1) + f"{K[site]:.3f}", s, count=1)
    open("out/Soils/" + f, "w", encoding="utf-8").write(s)
rows = []
for k in H.CATS:
    o, r = O[k], R[k]; row = dict(Site=k[0], Treatment=k[1])
    row.update(zip(["Runoff obs (mm)", "Runoff pred (mm)", "Runoff P:O", "Runoff NSE 3-day"], H.series_stats(o["ro"], r.runoff.reindex(o["ro"].index).fillna(0))))
    for kind, b, C, nm in (("sm", B, K, "Soil movement"), ("ss", BS, A, "Suspended")):
        p = H.sed_pred(r, o[kind].index, kind, k[0], b, C[k[0]])
        row.update(zip([f"{nm} obs (t/ha)", f"{nm} pred (t/ha)", f"{nm} P:O", f"{nm} NSE 3-day"], H.series_stats(o[kind], p)))
    row.update(zip(["PAW RMSE (mm)", "PAW bias (mm)", "PAW samples"], H.paw_stats(r, o["paw"])))
    rows.append(row)
S = pd.DataFrame(rows)
prev = pd.read_csv("fit_statistics_refit.csv"); prev = prev[prev.set.str.startswith("previous")]
FIT = P["cn_cona"]
par = pd.DataFrame([
    ["CN entered, tilled", 76.9, round(FIT["Greenmount"]["cn_tilled"], 1), 82.6, round(FIT["Greenwood"]["cn_tilled"], 1), 80.5, round(FIT["Wallumbilla"]["cn_tilled"], 1)],
    ["CN entered, zero till", 84.1, round(FIT["Greenmount"]["cn_tilled"], 1) + 7.2, 90.1, round(FIT["Greenwood"]["cn_tilled"], 1) + 7.5, None, None],
    ["Cona", 6.82, round(FIT["Greenmount"]["cona"], 2), 8.33, round(FIT["Greenwood"]["cona"], 2), 6.08, round(FIT["Wallumbilla"]["cona"], 2)],
    ["K (soil movement)", 0.450, K["Greenmount"], 0.537, K["Greenwood"], 0.259, K["Wallumbilla"]],
    ["A, bare-soil suspended conc (g/L)", 9.18, A["Greenmount"], 10.81, A["Greenwood"], 13.87, A["Wallumbilla"]],
    ["Soil movement cover coefficient (shared)", 0.057, B, 0.057, B, 0.057, B],
    ["Suspended cover coefficient (shared)", 0.0388, BS, 0.0388, BS, 0.0388, BS],
    ["CN reduction at full cover (shared, not refitted)", 14.8, 14.8, 14.8, 14.8, 14.8, 14.8],
], columns=["Parameter", "Greenmount before", "Greenmount refit", "Greenwood before", "Greenwood refit", "Wallumbilla before", "Wallumbilla refit"])
pooled = pd.read_csv("fit_statistics_refit_pooled.csv")
json.dump(dict(K=K, A=A, b=B, bs=BS), open("out/final_sediment_parameters.json", "w"), indent=1)
with pd.ExcelWriter("out/Watbal2026_refit_Dec2026.xlsx", engine="openpyxl") as xw:
    par.to_excel(xw, "Parameters", index=False)
    S.to_excel(xw, "Statistics", index=False)
    prev.drop(columns="set").to_excel(xw, "Previous params, new data", index=False)
    pooled.to_excel(xw, "Pooled", index=False)
    pd.DataFrame({"Notes": [
        "Watbal2026 main (1 Dec 2026), 2026 site soils and contour bay vege files; continuous runs from the start of each climate file at 50% PAWC, no soil water resets.",
        "Observations: regenerated from the event summary sheets (Dec 2026): Greenwood .sim, Greenmount events (to end 1986), Wallumbilla daily (to May 1996, series only while a bay of that group was monitored).",
        "PAW: Greenmount treatment series to end 1986; Greenwood adjusted series; Wallumbilla Chisel bays (Tilled) and Min till.",
        "Fit: per site, CN (tilled) solved for runoff P:O = 1 and Cona for minimum pooled PAW RMSE; zero-till offset and CN cover reduction kept.",
        "Sediment: shared cover coefficients fitted jointly (sum log(P:O)^2 + 0.25(1 - pooled 3-day NSE)), rounded (0.060, 0.038); K and A rescaled to site P:O = 1. Wallumbilla soil movement is fitted for the first time (sheet values).",
        "Sediment days with runoff but no recorded load are excluded from sediment statistics (previously counted as zero).",
        "No independent test: all statistics are on the calibration data.",
    ]}).to_excel(xw, "Notes", index=False)
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
wb = load_workbook("out/Watbal2026_refit_Dec2026.xlsx")
for ws in wb:
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="305496"); c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[1].height = 32; ws.freeze_panes = "A2"
    for col in ws.columns:
        L = col[0].column_letter
        ws.column_dimensions[L].width = 150 if ws.title == "Notes" else (34 if L == "A" and ws.title == "Parameters" else 13)
        for c in col[1:]:
            if isinstance(c.value, float):
                c.number_format = "0.000" if abs(c.value) < 10 else "0.0"
wb.save("out/Watbal2026_refit_Dec2026.xlsx")
pd.set_option("display.width", 250); print(par.to_string()); print(S.round(2).to_string())
