import os
HERE = os.path.dirname(os.path.abspath(__file__))
"""Event statistics rerun on the corrected compiled table (three_site_events.csv, 529 dated events).
Same methods as the November analysis of Three_sites_clean_data.xlsx, where the data allow."""
import json, warnings
import numpy as np, pandas as pd, statsmodels.formula.api as smf
warnings.filterwarnings('ignore')
rng = np.random.default_rng(7)

d = pd.read_csv(os.path.join(HERE, 'three_site_events.csv'), parse_dates=['date'])
# Greenmount 10-day prior rain from the site's daily climate (sum of the 10 days before the rain day)
clim = pd.read_csv(os.path.join(HERE, '..', '..', '..', 'greenmount', 'daily_climate.csv'), parse_dates=['date']).set_index('date').rain_mm
p10 = clim.rolling(10).sum().shift(1)
m = d.site == 'Greenmount'
d.loc[m, 'rain_prev10d_mm'] = d.loc[m, 'date'].map(p10).values
d['storm'] = d.site + d.date.dt.strftime('%Y%m%d')
d = d.rename(columns={'rain_mm': 'P', 'rain_prev10d_mm': 'P10', 'runoff_mm': 'Q', 'cover_pct': 'cover', 'roughness_1_5': 'rough',
                      'i30_mm_h': 'I30', 'peak_runoff_mm_h': 'qp', 'soil_movement_t_ha': 'SMr', 'suspended_sediment_t_ha': 'SS', 'site': 'Site'})
d['SM'] = np.where(d.SMr.notna() & d.SS.notna(), np.maximum(d.SMr, d.SS), d.SMr)     # total >= suspended (rounding)
d['Ctot'] = np.where(d.Q > 0, 100 * d.SM / d.Q, np.nan)
d['Css'] = np.where(d.Q > 0, 100 * d.SS / d.Q, np.nan)                                  # flow-weighted TSS, g/L
d['bed'] = d.SM - d.SS
d['lP'] = np.log(d.P.where(d.P > 0)); d['P10s'] = d.P10 / 10
d['lI'] = np.log(d.I30.clip(lower=1)); d['lQp'] = np.log(d.qp.clip(lower=0.5))
out = {'n_events': len(d), 'n_storms': int(d.storm.nunique())}

RESP = {'Runoff': ('np.log(Q)', lambda x: x[x.Q > 0]),
        'Soil movement': ('np.log(SM)', lambda x: x[(x.Q >= 1) & (x.SM > 0)]),
        'Total conc.': ('np.log(Ctot)', lambda x: x[(x.Q >= 1) & (x.SM > 0)]),
        'Suspended conc. (TSS)': ('np.log(Css)', lambda x: x[(x.Q >= 1) & (x.SS > 0)])}
CON = {'Rain 25 → 50 mm': ('lP', np.log(2)), '10-day rain 20 → 80 mm': ('P10s', 6.0), 'Cover 5 → 50%': ('cover', 45.0),
       'Roughness 1 → 3': ('rough', 2.0), 'I30 15 → 40 mm/h': ('lI', np.log(40 / 15)), 'Peak runoff 2.5 → 10 mm/h': ('lQp', np.log(4))}
TERMS = {'lP': 'Rain depth', 'P10s': '10-day rain', 'cover': 'Cover', 'rough': 'Roughness', 'C(Site)': 'Site', 'lI': 'I30', 'lQp': 'Peak runoff'}

def eff(m):
    return {k: float(np.exp(m.params[v] * dx) - 1) * 100 for k, (v, dx) in CON.items() if v in m.params}

def fit_set(name, base, data, boot=300):
    res = {}
    for o, (y, sel) in RESP.items():
        f = base if not (o == 'Runoff' and 'lQp' in base) else base.replace(' + lQp', '')
        cols = [c for c in ['lP', 'P10s', 'cover', 'rough', 'lI', 'lQp'] if c in f]
        g = sel(data).replace([np.inf, -np.inf], np.nan)
        yv = {'np.log(Q)': 'Q', 'np.log(SM)': 'SM', 'np.log(Ctot)': 'Ctot', 'np.log(Css)': 'Css'}[y]
        g = g[g[yv] > 0].dropna(subset=cols + [yv])
        if g.Site.nunique() < 2: f2 = f.replace('C(Site) + ', '')
        else: f2 = f
        mdl = smf.ols(f'{y} ~ {f2}', g).fit()
        terms = [t.strip() for t in f2.split('+')]
        uniq = {}
        for t in terms:
            red = ' + '.join(x for x in terms if x != t) or '1'
            uniq[TERMS[t]] = mdl.rsquared - smf.ols(f'{y} ~ {red}', g).fit().rsquared
        storms = g.storm.unique(); B = []
        for _ in range(boot):
            gb = pd.concat([g[g.storm == s] for s in rng.choice(storms, len(storms))])
            B.append(eff(smf.ols(f'{y} ~ {f2}', gb).fit()))
        B = pd.DataFrame(B)
        site = {s: float(np.exp(mdl.params.get(f'C(Site)[T.{s}]', np.nan)) - 1) * 100 for s in ['Greenwood', 'Wallumbilla']}
        res[o] = dict(n=len(g), R2=mdl.rsquared, eff=eff(mdl), ci={k: [float(B[k].quantile(.025)), float(B[k].quantile(.975))] for k in B},
                      unique=uniq, site=site)
        print(f'{name:22s} {o:22s} n={len(g):3d} R2={mdl.rsquared:.2f} ' +
              ' '.join(f"{k.split(' ')[0]}:{v:+.0f}%{'*' if not (res[o]['ci'][k][0] < 0 < res[o]['ci'][k][1]) else ''}" for k, v in res[o]['eff'].items()))
    return res

# 1. Drivers: all sites, no roughness (Greenmount Burnt has none); then with roughness on the subset that has it
out['drivers'] = fit_set('all sites', 'C(Site) + lP + P10s + cover', d)
out['drivers_rough'] = fit_set('with roughness', 'C(Site) + lP + P10s + cover + rough', d)
# 2. Intensity: Greenwood + Wallumbilla only
gw = d[d.Site.isin(['Greenwood', 'Wallumbilla'])]
out['gwwb_daily'] = fit_set('GW+WB daily', 'C(Site) + lP + P10s + cover + rough', gw, boot=200)
out['gwwb_I30'] = fit_set('GW+WB +I30', 'C(Site) + lP + P10s + cover + rough + lI', gw, boot=200)
out['gwwb_peak'] = fit_set('GW+WB +peak', 'C(Site) + lP + P10s + cover + rough + lQp', gw, boot=200)

# 3. Within-storm cover classes (storms recorded on 2+ catchments)
e = d[(d.Q >= 1)].copy()
e['covbin'] = pd.cut(e.cover, [-0.1, 10, 20, 40, 60, 101], labels=['<10', '10–20', '20–40', '40–60', '>60'])
multi = e.groupby('storm').storm.transform('size') >= 2
bins = {}
for y, lab in [('np.log(Ctot)', 'total'), ('np.log(Css)', 'tss')]:
    g = e[multi & ((e.SM > 0) if lab == 'total' else (e.SS > 0))].dropna(subset=['cover'])
    mm = smf.ols(f'{y} ~ C(storm) + C(covbin)', g).fit(cov_type='cluster', cov_kwds={'groups': g.storm}); ci = mm.conf_int()
    r = [{'bin': '<10', 'b': 0, 'lo': 0, 'hi': 0, 'n': int((g.covbin == '<10').sum())}]
    for b in ['10–20', '20–40', '40–60', '>60']:
        k = f'C(covbin)[T.{b}]'
        r.append({'bin': b, 'b': 100 * (np.exp(mm.params[k]) - 1), 'lo': 100 * (np.exp(ci.loc[k, 0]) - 1), 'hi': 100 * (np.exp(ci.loc[k, 1]) - 1), 'n': int((g.covbin == b).sum())})
    ml = smf.ols(f'{y} ~ C(storm) + cover', g).fit(cov_type='cluster', cov_kwds={'groups': g.storm})
    bins[lab] = dict(classes=r, coef=float(-ml.params.cover), se=float(ml.bse.cover), n=len(g), storms=int(g.storm.nunique()))
    print('within-storm', lab, 'b=%.4f se %.4f' % (-ml.params.cover, ml.bse.cover), [(x['bin'], round(x['b'])) for x in r])
    # roughness within storm (subset with roughness)
    gr = g.dropna(subset=['rough'])
    mr = smf.ols(f'{y} ~ C(storm) + cover + rough', gr).fit(cov_type='cluster', cov_kwds={'groups': gr.storm})
    bins[lab]['rough'] = float(np.exp(mr.params.rough) - 1); bins[lab]['rough_p'] = float(mr.pvalues.rough)
    for s in ['Greenmount', 'Greenwood', 'Wallumbilla']:
        gs = gr[gr.Site == s]
        if gs.rough.nunique() > 1:
            ms = smf.ols(f'{y} ~ C(storm) + cover + rough', gs).fit(cov_type='cluster', cov_kwds={'groups': gs.storm})
            bins[lab][f'rough_{s}'] = [float(np.exp(ms.params.rough) - 1), float(ms.pvalues.rough)]
            bins[lab][f'cover_{s}'] = [float(-ms.params.cover), float(ms.pvalues.cover)]
    print('   roughness per class', {k: (round(v[0] * 100), round(v[1], 3)) if isinstance(v, list) else v for k, v in bins[lab].items() if k.startswith(('rough', 'cover_'))})
out['bins'] = bins

# 4. Sites and bedload
sites = {}
for s, g in d.groupby('Site'):
    q = g[g.Q >= 1]
    both = g[g.SM.notna() & g.SS.notna() & (g.SM > 0)]
    sites[s] = dict(events=len(g), slope=float(g.slope_pct.iloc[0]), LS=float(g.LS.iloc[0]),
                    tss_median_mg_l=float(q.Css.median() * 1000), tss_flow_wtd_mg_l=float(1000 * 100 * q.SS.sum() / q.Q[q.SS.notna()].sum()),
                    ctot_median=float(q.Ctot.median()), ctot_flow_wtd=float(100 * q.SM.sum() / q.Q[q.SM.notna()].sum()),
                    bed_share_load=float(both.bed.sum() / both.SM.sum()), bed_share_median_event=float((both.bed / both.SM).median()),
                    bed_share_events_over_1t=float((both[both.SM >= 1].bed / both[both.SM >= 1].SM).median()) if (both.SM >= 1).any() else None,
                    SM_total=float(g.SM.sum()), SS_total=float(g.SS.sum()))
    print(s, {k: round(v, 2) if isinstance(v, float) else v for k, v in sites[s].items()})
out['sites'] = sites
# bedload by treatment (load-weighted)
bt = []
for (s, t), g in d.groupby(['Site', 'treatment']):
    both = g[g.SM.notna() & g.SS.notna()]
    if both.SM.sum() > 0:
        bt.append(dict(site=s, treatment=t, cover=float(g.cover.mean()), SM=float(both.SM.sum()), SS=float(both.SS.sum()),
                       bed_share=float(both.bed.sum() / both.SM.sum()), delivery_ratio=float(both.SS.sum() / both.SM.sum())))
out['bed_by_treatment'] = bt
print(pd.DataFrame(bt).round(2).to_string())

# 5. Load concentration
L = d[d.Q > 0]
x = np.sort(L.SM.dropna().values)[::-1]; qv = np.sort(L.Q.values)[::-1]
out['load'] = dict(n=len(L), top10_SM=float(x[:len(x) // 10].sum() / x.sum()), top10_Q=float(qv[:len(qv) // 10].sum() / qv.sum()))
for s, g in L.groupby('Site'):
    xs = np.sort(g.SM.dropna().values)[::-1]; out['load'][s] = dict(top10_SM=float(xs[:max(1, len(xs) // 10)].sum() / xs.sum()), top5_SM=float(xs[:5].sum() / xs.sum()))
big = L.groupby('storm').SM.sum().sort_values(ascending=False).head(5)
out['load']['largest_storms'] = {k: float(v) for k, v in big.items()}
print('load', out['load'])
# storm identity vs conditions
e2 = d[(d.Q >= 1) & (d.SM > 0)]
out['r2_storm'] = {y: float(smf.ols(f'{y} ~ C(storm)', e2.dropna(subset=['Css']) if 'Css' in y else e2).fit().rsquared) for y in ['np.log(SM)', 'np.log(Ctot)', 'np.log(Css)']}
print('storm R2', out['r2_storm'])

# 6. Daily-data error by I30 class (Greenwood + Wallumbilla, observed runoff, daily-form concentration)
g = gw[(gw.Q >= 1) & (gw.SM > 0)].dropna(subset=['cover', 'rough', 'I30']).copy()
def ratio_table(formula):
    mm = smf.ols(f'np.log(Ctot) ~ {formula}', g).fit()
    pred = np.exp(mm.predict(g)) * g.Q / 100
    k = {s: g.SM[g.Site == s].sum() / pred[g.Site == s].sum() for s in g.Site.unique()}   # load-matched per site
    return pred * g.Site.map(k)
g['pd'] = ratio_table('C(Site) + cover + rough')
g['pi'] = ratio_table('C(Site) + cover + rough + lI')
st = g.groupby('storm').agg(I30=('I30', 'first'), SM=('SM', 'sum'), pd=('pd', 'sum'), pi=('pi', 'sum'))
st['cls'] = pd.cut(st.I30, [0, 15, 25, 40, 500], labels=['under 15', '15–25', '25–40', 'over 40'])
tab = st.groupby('cls').agg(storms=('SM', 'size'), obs=('SM', 'sum'), pd=('pd', 'sum'), pi=('pi', 'sum'))
tab['ratio_daily'] = tab.obs / tab.pd; tab['ratio_I30'] = tab.obs / tab.pi
out['i30_classes'] = tab.reset_index().astype({'cls': str}).to_dict('records')
print(tab.round(2))
json.dump(out, open(os.path.join(HERE, 'event_stats.json'), 'w'), default=float, indent=1)
