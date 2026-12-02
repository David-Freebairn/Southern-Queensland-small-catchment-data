"""
regenerate_site_series.py — rebuild a site's runoff/sediment series (data-package format) from the
authoritative event table (event_rules.py), with the event sheets as the authority.

Usage:
    python regenerate_site_series.py <site> <Site_events_authoritative.csv> <site_windows.csv>
                                     <package runoff csv> <daily_climate.csv> <out.csv>

* Series = the 'series' column (Greenmount: Burnt, Incorporated, Mulch, Zero till, Summer crop, Pasture;
  Wallumbilla: Tilled, Min till, Pasture). Bays without a series are left out. Where two or more bays share
  a series in one event, values are averaged (n_bays gives the count).
* Each event is booked to the package day(s) it matched (site_windows.csv, compare_sheets_package.py), so the
  package's date convention is kept (Wallumbilla: usually sheet date + 2 days). Unmatched events take the
  median offset of matched events in the same year (or all years). Multi-day windows are split by the
  package's daily runoff for that series, else the other series' shares, else the wettest day.
* Package days with runoff that no event sheet covers are kept, marked source = 'package only'.
* Greenmount: event days only (as the package). Wallumbilla: continuous daily rows (as the package).
"""
import sys
import numpy as np, pandas as pd

VARS = ["runoff_mm", "soil_movement_t_ha", "suspended_sediment_t_ha"]


def main(site, auth_p, win_p, pkg_p, clim_p, out_p):
    a = pd.read_csv(auth_p, parse_dates=["date"])
    a = a[a.series.notna() & (a.series != "")]
    win = pd.read_csv(win_p).set_index("code").window
    pkg = pd.read_csv(pkg_p, parse_dates=["date"])
    if "soil_movement_t_ha" not in pkg:
        pkg["soil_movement_t_ha"] = np.nan
    rain = pd.read_csv(clim_p, parse_dates=["date"]).set_index("date").rain_mm
    ev = a.groupby("code").date.first().sort_values()

    # offsets of matched events
    off = {}
    for code, d in ev.items():
        w = win.get(code)
        if isinstance(w, str) and w[:2] in ("19", "20"):
            off[code] = (pd.Timestamp(w.split(" + ")[0]) - d).days
    offs = pd.Series(off)
    log, recs = [], []
    pk = pkg.set_index(["date", "treatment"]).runoff_mm
    for code, d in ev.items():
        w = win.get(code)
        if isinstance(w, str) and w[:2] in ("19", "20"):
            days = [pd.Timestamp(x) for x in w.split(" + ")]
        else:
            same_yr = offs[[ev[c].year == d.year for c in offs.index]] if len(offs) else offs
            k = int(same_yr.median()) if len(same_yr) else (int(offs.median()) if len(offs) else 0)
            days = [d + pd.Timedelta(days=k)]
            log.append(f"{code}: no package match; booked to {days[0].date()} (sheet date + {k})")
        g = a[a.code == code]
        for ser, gg in g.groupby("series"):
            vals = {"runoff_mm": gg.runoff_mm.mean(), "soil_movement_t_ha": gg.SM_final.mean(),
                    "suspended_sediment_t_ha": gg.SS_final.mean()}
            if len(days) > 1:
                q = pd.Series([pk.get((x, ser), np.nan) for x in days], index=days)
                if q.isna().all() or q.fillna(0).sum() <= 0:
                    oth = pd.DataFrame({t: [pk.get((x, t), np.nan) for x in days] for t in pkg.treatment.unique() if t != ser},
                                       index=days).fillna(0)
                    q = (oth / oth.sum()).mean(axis=1) if (oth.sum() > 0).any() else pd.Series(0.0, index=days)
                q = q.fillna(0).clip(lower=0)
                share = q / q.sum() if q.sum() > 0 else pd.Series([1.0 if x == max(days, key=lambda y: rain.get(y, 0)) else 0.0 for x in days], index=days)
            else:
                share = pd.Series([1.0], index=days)
            for day, sh in share.items():
                if sh == 0 and len(days) > 1:
                    continue
                recs.append({"date": day, "treatment": ser, **{k: (v * sh if pd.notna(v) else np.nan) for k, v in vals.items()},
                             "event_code": code, "n_bays": len(gg), "source": "event sheet"})
    r = pd.DataFrame(recs)
    r = r.groupby(["date", "treatment"], as_index=False).agg(
        runoff_mm=("runoff_mm", lambda x: x.sum(min_count=1)), soil_movement_t_ha=("soil_movement_t_ha", lambda x: x.sum(min_count=1)),
        suspended_sediment_t_ha=("suspended_sediment_t_ha", lambda x: x.sum(min_count=1)),
        event_code=("event_code", lambda x: "+".join(dict.fromkeys(x))), n_bays=("n_bays", "max"), source=("source", "first"))

    # package days with runoff not covered by any sheet event
    covered = set(r.date)
    extra = pkg[(pkg.runoff_mm.fillna(0) > 0) & ~pkg.date.isin(covered)].copy()
    extra["source"] = "package only"; extra["event_code"] = ""; extra["n_bays"] = np.nan
    r = pd.concat([r, extra[["date", "treatment"] + VARS + ["event_code", "n_bays", "source"]]], ignore_index=True)

    if site == "wallumbilla":
        span = pd.date_range(min(pkg.date.min(), r.date.min()), max(pkg.date.max(), r.date.max()))
        sers = sorted(set(pkg.treatment) | set(r.treatment))
        full = pd.MultiIndex.from_product([span, sers], names=["date", "treatment"])
        r = r.set_index(["date", "treatment"]).reindex(full).reset_index()
        for v in ["runoff_mm", "suspended_sediment_t_ha", "soil_movement_t_ha"]:
            r[v] = r[v].where(r.source.notna(), 0.0)
        r["source"] = r.source.fillna("")
        r["event_code"] = r.event_code.fillna("")
    r["rain_mm"] = r.date.map(rain)
    r = r.sort_values(["date", "treatment"])
    cols = ["date", "treatment", "rain_mm"] + VARS + ["event_code", "n_bays", "source"]
    r[cols].to_csv(out_p, index=False, float_format="%.4g", date_format="%Y-%m-%d")
    return r, extra, log


if __name__ == "__main__":
    r, extra, log = main(*sys.argv[1:7])
    print("\n".join(log))
    print("package-only days kept:", extra.date.dt.date.nunique(), sorted(set(extra.date.dt.year)))
