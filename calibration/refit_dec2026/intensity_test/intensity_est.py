"""Same fit, with I30 estimated from the day's climate rain (I30 = a * rain^m fitted to the sheet I30), as a model could use every day."""
import pickle, numpy as np, pandas as pd
import intensity as X   # reuses data, runs; its fits are skipped via the guard below
rain = {s: pd.read_csv(f"/home/claude/southern-queensland-small-catchment-data/{s.lower()}/daily_climate.csv", parse_dates=["date"]).set_index("date").rain_mm for s in X.SITES}
# pairs of sheet I30 and the climate rain on the same booked day
pts = []
for k in X.H.CATS:
    f = X.FAC[k].dropna()
    for d, v in f.items():
        r = rain[k[0]].get(d, np.nan)
        if r > 1: pts.append((k[0], d, v, r))
P = pd.DataFrame(pts, columns=["site", "date", "I30", "rain"]).drop_duplicates(["site", "date"])
m, a = np.polyfit(np.log(P.rain), np.log(P.I30), 1); a = np.exp(a)
r2 = np.corrcoef(np.log(P.rain), np.log(P.I30))[0, 1] ** 2
print(f"I30 = {a:.2f} * rain^{m:.2f}  (n={len(P)}, R2 of logs {r2:.2f})", flush=True)
for k in X.H.CATS:
    idx = X.O[k]["ro"].index
    X.FAC[k] = pd.Series(a * rain[k[0]].reindex(idx).clip(lower=0.1).values ** m, index=idx)
for kind in ("sm", "ss"):
    r = X.fit(kind, True)
    print(kind, "estimated I30", "b %.4f exp %.3f" % (r["b"], r["exp"]), {s: round(v, 3) for s, v in r["C"].items()},
          "NSE daily %.3f 3-day %.3f log-error SD %.2f" % (r["NSE_daily"], r["NSE3"], r["log_err_sd"]), flush=True)
