"""
cal_harness.py — Watbal2026 three-site calibration harness on the app engine (core.run_simulation._run_daily).

Model: 2026 site soil files (zero-till files at Greenmount/Greenwood) and contour-bay vege files, run continuously
from the start of each climate file at 50 % PAWC, no soil water resets (as the Dec 2026 runs).
Observations: OBS='new' -> regenerated series from the event summary sheets (Dec 2026);
              OBS='pkg' -> the data package files used for the 1 Dec 2026 results.
Sediment computed after the run from daily runoff and total cover (Q > 1 mm):
  soil movement = 16.52·exp(−b·cover%)·LS·K·Q/10;  suspended = A·exp(−bs·cover%)·Q/100.
"""
import io, os, sys, contextlib
import numpy as np, pandas as pd

W = os.environ.get("WB", "/tmp/claude-0/-home-claude/899811f9-43bf-52f7-a65b-123414816081/scratchpad/cal/wb/")
PKG = os.environ.get("PKG", "/tmp/claude-0/-home-claude/899811f9-43bf-52f7-a65b-123414816081/scratchpad/s3/pkg/")
NEW = os.environ.get("NEWOBS", "/mnt/user-data/outputs/")
sys.path.insert(0, W)
from core.soil_xml import read_soil_xml
from core.soil import cn_input_to_internal
from core.vege import read_vege
from core.read_p51 import read_p51
from core.run_simulation import _run_daily, _make_vege_fn
from core.waterbalance import calc_ls_factor

CLIM = {"Greenmount": "Greenmount catchment.P51", "Greenwood": "Greenwood catchmenr.p51", "Wallumbilla": "Wallumbilla catchment.p51"}
SOIL = {("Greenmount", False): "Greenmount_Black_earth_2026.soil", ("Greenmount", True): "Greenmount_Black_earth_2026_zero_till.soil",
        ("Greenwood", False): "Greenwood_Grey_clay_2026.soil", ("Greenwood", True): "Greenwood_Grey_clay_2026_zero_till.soil",
        ("Wallumbilla", False): "Wallumbilla_Brown_sodosol_2026.soil"}
VEGE = {("Greenmount", "Burnt"): "Greenmount_wheat_stubble_burnt", ("Greenmount", "Incorporated"): "Greenmount_wheat_stubble_incorporated",
        ("Greenmount", "Mulch"): "Greenmount_wheat_stubble_mulch", ("Greenmount", "Zero till"): "Greenmount_Wheat_zero_till",
        ("Greenwood", "Burnt"): "Greenwood_wheat_stubble_burnt", ("Greenwood", "Incorporated"): "Greenwood_wheat_stubble_incorporated",
        ("Greenwood", "Mulch"): "Greenwood_wheat_stubble_mulch", ("Greenwood", "Zero till"): "Greenwood_Wheat_zero_till",
        ("Wallumbilla", "Tilled"): "Wallumbilla_chisel", ("Wallumbilla", "Min till"): "Wallumbilla_Minimum_tillage"}
CATS = list(VEGE)
GEOM = {"Greenmount": (7, 60), "Greenwood": (5, 35), "Wallumbilla": (2, 100)}
LS = {s: calc_ls_factor(*g) for s, g in GEOM.items()}

_met, _soil, _vfn = {}, {}, {}


def met(site):
    if site not in _met:
        with contextlib.redirect_stdout(io.StringIO()):
            _met[site] = read_p51(W + "Climate files/" + CLIM[site])[1]
    return _met[site]


def soil(site, zt):
    k = (site, zt)
    if k not in _soil:
        _soil[k] = read_soil_xml(W + "Soils/" + SOIL[k])
    import copy
    return copy.deepcopy(_soil[k])


def vfn(site, t):
    k = (site, t)
    if k not in _vfn:
        _vfn[k] = _make_vege_fn(read_vege(W + "Vegetation descriptions/Contour bay catchments 2026/" + VEGE[k] + ".vege"))
    return _vfn[k]


def is_zt(site, t):
    return t == "Zero till" and site != "Wallumbilla"


def run(site, t, cn=None, cona=None):
    """cn: entered (tilled) CN; zero till keeps its file offset over the tilled file."""
    zt = is_zt(site, t)
    p = soil(site, zt)
    if cn is not None:
        off = soil(site, True).cn_input - soil(site, False).cn_input if zt else 0.0
        p.cn_input = cn + off
        p.cn2_bare = cn_input_to_internal(cn + off, p.cn_reference_wetness)
    if cona is not None:
        p.cona = cona
    fn = vfn(site, t)
    with contextlib.redirect_stdout(io.StringIO()):
        r = _run_daily(met(site), p, fn)[0]
    if "date" in r.columns:
        r = r.set_index(pd.to_datetime(r["date"]))
    tot = np.array([fn(int(d.dayofyear))[1] for d in r.index]) * 100
    return pd.DataFrame({"runoff": r.runoff, "paw": r.pasw, "cover": np.minimum(tot, 100)}, index=r.index), r


# ---------------------------------------------------------------- observations
GW_START = {"Burnt": "1979-01-01", "Incorporated": "1979-01-01", "Mulch": "1979-01-01", "Zero till": "1980-11-01"}
GM_END = "1986-12-31"                 # David: Greenmount analysis stops at end 1986
WB_END_NEW = "1996-05-31"             # last event sheet R69 (2 May 1996)
WB_RO_END_PKG = {"Tilled": "1997-12-31", "Min till": "1995-06-30"}
GW_COL = {"Burnt": "Burnt", "Incorporated": "Incorp", "Mulch": "Mulch", "Zero till": "Zero_till"}


def _gw_sim(path):
    lines = [l for l in open(path, encoding="latin-1").read().splitlines() if not l.startswith("//")]
    d = pd.read_csv(io.StringIO("\n".join(lines[1:])))
    d["Date"] = pd.to_datetime(d.Date, dayfirst=True)
    return d.set_index("Date")


def observations(mode):
    """Returns {cat: dict(ro, sm, ss, paw)}: daily Series over the measured period (sm/ss NaN = not measured)."""
    O = {}
    # --- PAW (same source for both modes)
    gm_sw = pd.read_csv(PKG + "greenmount/soil_water.csv", parse_dates=["date"])
    gw_sw = pd.read_csv(PKG + "greenwood/soil_water.csv", parse_dates=["date"])
    wb_sw = pd.read_csv(PKG + "wallumbilla/soil_water.csv", parse_dates=["date"])
    paw = {}
    for t in ["Burnt", "Incorporated", "Mulch", "Zero till"]:
        x = gm_sw[gm_sw.treatment == t].set_index("date").paw_mm
        paw[("Greenmount", t)] = x[x.index <= (GM_END if mode == "new" else "1989-04-30")]
        paw[("Greenwood", t)] = gw_sw[gw_sw.treatment == t].set_index("date").paw_adjusted_mm
    paw[("Wallumbilla", "Tilled")] = wb_sw[(wb_sw.treatment == "Tilled") & (wb_sw.implement == "Chisel")].set_index("date").paw_mm
    paw[("Wallumbilla", "Min till")] = wb_sw[wb_sw.treatment == "Min till"].set_index("date").paw_mm

    if mode == "pkg":
        gm = pd.read_csv(PKG + "greenmount/events_runoff_sediment.csv", parse_dates=["date"])
        gw = pd.read_csv(PKG + "greenwood/events_runoff_sediment.csv", parse_dates=["date"])
        wb = pd.read_csv(PKG + "wallumbilla/daily_runoff_sediment.csv", parse_dates=["date"])
    else:
        gm = pd.read_csv(NEW + "Greenmount_events_runoff_sediment_regenerated.csv", parse_dates=["date"])
        gws = _gw_sim(NEW + "Greenwood_runoff_sediment_regenerated.sim")
        wb = pd.read_csv(NEW + "Wallumbilla_daily_runoff_sediment_regenerated.csv", parse_dates=["date"])

    # Greenmount: measured years = years with any row for the treatment, from its first row, to END
    end = GM_END if mode == "new" else "1989-04-30"
    for t in ["Burnt", "Incorporated", "Mulch", "Zero till"]:
        e = gm[gm.treatment == t].groupby("date").agg(lambda x: x.sum(min_count=1) if x.dtype != object else x.iloc[0])
        e = e[[c for c in ["runoff_mm", "soil_movement_t_ha", "suspended_sediment_t_ha"]]].astype(float)
        idx = pd.date_range("1976-04-25", end)
        yrs = set(e.index.year); m = idx.year.isin(yrs) & (idx >= e.index.min())
        idx = idx[m]
        ro = e.runoff_mm.reindex(idx)
        sm = e.soil_movement_t_ha.reindex(idx); ss = e.suspended_sediment_t_ha.reindex(idx)
        listed = idx.isin(e.index)
        if mode == "pkg":          # as the Dec 2026 runs: unlisted and blank = 0
            ro, sm, ss = ro.fillna(0), sm.fillna(0), ss.fillna(0)
        else:                      # unlisted days = no runoff (0); listed but blank = not measured (NaN)
            ro = ro.where(listed, 0.0).fillna(0.0)
            sm = sm.where(listed, 0.0); ss = ss.where(listed, 0.0)
        O[("Greenmount", t)] = dict(ro=ro, sm=sm, ss=ss)

    for t in ["Burnt", "Incorporated", "Mulch", "Zero till"]:
        idx = pd.date_range(GW_START[t], "1984-04-30")
        if mode == "pkg":
            e = gw[gw.treatment == t].groupby("date").sum(numeric_only=True)
            ro = e.runoff_mm.reindex(idx).fillna(0.0); sm = e.soil_movement_t_ha.reindex(idx).fillna(0.0)
            ss = e.suspended_sediment_t_ha.reindex(idx).fillna(0.0)
        else:
            c = GW_COL[t]; listed = idx.isin(gws.index)
            ro = gws[f"{c}_Runoff_mm"].reindex(idx).where(listed, 0.0).fillna(0.0)
            sm = gws[f"{c}_Soil_movement_t_ha"].reindex(idx).where(listed, 0.0)
            ss = gws[f"{c}_Suspended_sediment_t_ha"].reindex(idx).where(listed, 0.0)
            # a listed day with no runoff on this bay and blank sediment = nothing happened
            nothing = listed & (ro == 0) & sm.isna()
            sm[nothing] = 0.0; ss[nothing & ss.isna()] = 0.0
        O[("Greenwood", t)] = dict(ro=ro, sm=sm, ss=ss)

    for t in ["Tilled", "Min till"]:
        e = wb[wb.treatment == t].set_index("date")
        if mode == "pkg":
            q = e.runoff_mm[(e.index >= "1983-01-01") & (e.index <= WB_RO_END_PKG[t])]
            s = e.suspended_sediment_t_ha[(e.index >= "1983-01-01") & (e.index <= "1995-02-28")]
            qq = q.reindex(s.index)
            bad = (s == 0) & (qq > 2); bad = bad | bad.shift(1, fill_value=False) | bad.shift(-1, fill_value=False)
            ss = s.where(~bad)
            O[("Wallumbilla", t)] = dict(ro=q, sm=None, ss=ss)
        else:
            e = e[(e.index >= "1983-01-01") & (e.index <= WB_END_NEW)]
            # monitored only between consecutive event sheets that both include a bay of this series
            # (series membership changes with the bay treatments; absent = not monitored, not zero runoff)
            ev_days = sorted(set(wb[(wb.source.fillna("").str.startswith("event sheet"))].date))
            have = set(wb[(wb.source.fillna("").str.startswith("event sheet")) & (wb.treatment == t)].date)
            mon = pd.Series(False, index=e.index)
            for d0, d1 in zip(ev_days[:-1], ev_days[1:]):
                if d0 in have and d1 in have:
                    mon[(mon.index >= d0) & (mon.index <= d1)] = True
            for d in have:
                if d in mon.index:
                    mon[d] = True
            e = e[mon.values]
            ro = e.runoff_mm.fillna(0.0)
            # sediment not measured where runoff > 0 and load blank (and +-1 day for 3-day sums)
            def mask(s):
                bad = s.isna() & (ro > 0)
                bad = bad | bad.shift(1, fill_value=False) | bad.shift(-1, fill_value=False)
                return s.where(~bad)
            O[("Wallumbilla", t)] = dict(ro=ro, sm=mask(e.soil_movement_t_ha), ss=mask(e.suspended_sediment_t_ha))
    for k in O:
        O[k]["paw"] = paw[k]
    return O


# ---------------------------------------------------------------- statistics
def r3(x):
    return x.rolling(3, center=True, min_periods=1).sum()


def nse(o, p):
    o, p = np.asarray(o, float), np.asarray(p, float)
    return float(1 - ((o - p) ** 2).sum() / ((o - o.mean()) ** 2).sum())


def sed_pred(run_df, idx, kind, site, b, c):
    q = run_df.runoff.reindex(idx).fillna(0); cv = run_df.cover.reindex(idx).fillna(0)
    if kind == "sm":
        return pd.Series(np.where(q > 1, 16.52 * np.exp(-b * cv) * LS[site] * c * q / 10, 0), index=idx)
    return pd.Series(np.where(q > 1, c * np.exp(-b * cv) * q / 100, 0), index=idx)


def series_stats(o, p):
    """P:O and 3-day NSE over days where o is known (3-day sums only over fully known windows)."""
    known = o.notna()
    po = p[known].sum() / o[known].sum() if o[known].sum() > 0 else np.nan
    o3 = r3(o.fillna(0)); p3 = r3(p.where(known, 0))
    full = known & known.shift(1, fill_value=True) & known.shift(-1, fill_value=True)
    return o[known].sum(), p[known].sum(), po, nse(o3[full], p3[full])


def paw_stats(run_df, obs):
    p = run_df.paw.reindex(obs.index); m = obs.notna() & p.notna()
    d = (p - obs)[m]
    return float(np.sqrt((d ** 2).mean())), float(d.mean()), int(m.sum())
