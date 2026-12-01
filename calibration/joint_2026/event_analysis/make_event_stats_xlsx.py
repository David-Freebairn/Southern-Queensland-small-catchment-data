import os
HERE = os.path.dirname(os.path.abspath(__file__))
import json
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L

R = json.load(open(os.path.join(HERE, 'event_stats.json')))
F = 'Arial'
f = lambda **k: Font(name=F, **k)
BOLD, NORM, GREY, H1, NOTE = f(bold=True), f(), f(color='999999'), f(bold=True, size=14), f(italic=True, size=9, color='555555')
HDR = PatternFill('solid', fgColor='E8E6DE')
PCT = '+0%;-0%;0%'
OUT = ['Runoff', 'Soil movement', 'Total conc.', 'Suspended conc. (TSS)']
def hdr(ws, r, vals, c0=1):
    for j, v in enumerate(vals):
        c = ws.cell(r, c0 + j, v); c.font = BOLD; c.fill = HDR; c.alignment = Alignment(wrap_text=True, vertical='center')
def widths(ws, w):
    for j, x in enumerate(w): ws.column_dimensions[L(j + 1)].width = x
def note(ws, r, t):
    c = ws.cell(r, 1, t); c.font = NOTE
def eff_table(ws, r0, block, keys, title):
    ws.cell(r0, 1, title).font = BOLD
    hdr(ws, r0 + 1, ['Condition (typical range)'] + OUT)
    for i, k in enumerate(keys):
        r = r0 + 2 + i; ws.cell(r, 1, k)
        for j, o in enumerate(OUT):
            e = block[o]['eff']
            if k in e:
                lo, hi = block[o]['ci'][k]
                c = ws.cell(r, 2 + j, e[k] / 100); c.number_format = PCT; c.font = GREY if lo < 0 < hi else NORM
            else:
                ws.cell(r, 2 + j, 'n/a').font = GREY
    r = r0 + 2 + len(keys)
    ws.cell(r, 1, 'Model R²').font = BOLD; ws.cell(r + 1, 1, 'Events (n)')
    for j, o in enumerate(OUT):
        ws.cell(r, 2 + j, block[o]['R2']).number_format = '0.00'; ws.cell(r + 1, 2 + j, block[o]['n'])
    return r + 2

wb = Workbook()
# ---------------- Summary
s = wb.active; s.title = 'Summary'
s['A1'] = 'Statistical analysis of event data (corrected table): Greenmount, Greenwood, Wallumbilla'; s['A1'].font = H1
s['A2'] = (f"Data: three_site_events.csv, {R['n_events']} dated catchment-events from {R['n_storms']} storms, 10 contour-bay catchments plus Wallumbilla pasture. "
           "Greenwood events corrected (measured suspended sediment, rills and fans). Rerun 1 Dec 2026."); s['A2'].font = NOTE
hdr(s, 4, ['#', 'Finding', 'Detail', 'Sheet'])
D = R['drivers']; B = R['bins']; S = R['sites']; LD = R['load']
rows = [
 (1, 'Weather sets how much runoff; cover sets how dirty it is',
  f"Rain 25->50 mm: runoff +{D['Runoff']['eff']['Rain 25 → 50 mm']:.0f}%, soil movement +{D['Soil movement']['eff']['Rain 25 → 50 mm']:.0f}%; 10-day rain 20->80 mm: runoff +{D['Runoff']['eff']['10-day rain 20 → 80 mm']:.0f}%. "
  f"Cover 5->50%: soil movement {D['Soil movement']['eff']['Cover 5 → 50%']:.0f}%, total conc. {D['Total conc.']['eff']['Cover 5 → 50%']:.0f}%, TSS {D['Suspended conc. (TSS)']['eff']['Cover 5 → 50%']:.0f}%.", 'Drivers'),
 (2, 'Cover reduces sediment concentration exponentially',
  f"Within storms: {100*B['total']['coef']:.1f}% per 1% cover (total), {100*B['tss']['coef']:.1f}% (TSS); >60% cover cuts total conc. {-B['total']['classes'][4]['b']:.0f}% and TSS {-B['tss']['classes'][4]['b']:.0f}% vs <10%.", 'Cover & roughness'),
 (3, 'Roughness reduces runoff, not concentration',
  f"Roughness 1->3: runoff {R['drivers_rough']['Runoff']['eff']['Roughness 1 → 3']:.0f}%; within storms no detectable effect on concentration at any site (changed from the earlier analysis).", 'Cover & roughness'),
 (4, 'Bigger storms carry dirtier runoff',
  f"Rain 25->50 mm raises total conc. {D['Total conc.']['eff']['Rain 25 → 50 mm']:.0f}%; at Greenwood and Wallumbilla this disappears once I30 is in the model, so rain depth is acting as an intensity proxy.", 'Drivers / Intensity'),
 (5, 'Intensity is the biggest missing driver (Greenwood, Wallumbilla)',
  f"I30 15->40 mm/h: soil movement +{R['gwwb_I30']['Soil movement']['eff']['I30 15 → 40 mm/h']:.0f}%; peak runoff 2.5->10 mm/h: +{R['gwwb_peak']['Soil movement']['eff']['Peak runoff 2.5 → 10 mm/h']:.0f}% (R² 0.35 -> 0.59). Daily data under-predict intense storms ~1.8x and over-predict gentle ones ~2.3x.", 'Intensity'),
 (6, 'Bedload dominates where slopes are steeper',
  f"Share of total soil movement that is bedload: Greenmount {100*S['Greenmount']['bed_share_load']:.0f}%, Greenwood {100*S['Greenwood']['bed_share_load']:.0f}%, Wallumbilla {100*S['Wallumbilla']['bed_share_load']:.0f}% (partial rill/fan records). Bedload share falls with cover: suspended share rises from 0.11-0.17 under burnt to 0.27-0.74 under zero till.", 'Sites & bedload'),
 (7, 'A few events carry most of the load',
  f"Largest 10% of events = {100*LD['top10_SM']:.0f}% of soil movement, {100*LD['top10_Q']:.0f}% of runoff; Greenwood's 5 largest events = {100*LD['Greenwood']['top5_SM']:.0f}%.", 'Load concentration'),
]
for i, r in enumerate(rows):
    for j, v in enumerate(r):
        c = s.cell(5 + i, 1 + j, v); c.font = BOLD if j == 1 else NORM; c.alignment = Alignment(wrap_text=True, vertical='top')
    s.row_dimensions[5 + i].height = 58
note(s, 13, 'Separate from the model work. See "Old vs new" for what changed with the corrected data, and Caveats before quoting numbers.')
widths(s, [4, 40, 90, 18])

# ---------------- Drivers
d = wb.create_sheet('Drivers')
d['A1'] = 'What drives each outcome: % change for a typical change in each condition'; d['A1'].font = H1
d['A2'] = 'Log-linear models with site as a factor. Grey = 95% bootstrap interval (resampling whole storms) includes no change. Concentrations are per mm of runoff (g/L).'; d['A2'].font = NOTE
k3 = ['Rain 25 → 50 mm', '10-day rain 20 → 80 mm', 'Cover 5 → 50%']
r = eff_table(d, 4, R['drivers'], k3, 'A. All three sites (no roughness, as Greenmount Burnt has none)')
r = eff_table(d, r + 1, R['drivers_rough'], k3 + ['Roughness 1 → 3'], 'B. With roughness (events with a roughness record)')
d.cell(r + 1, 1, 'Site effect vs Greenmount (model A)').font = BOLD
hdr(d, r + 2, ['Site'] + OUT)
for i, st in enumerate(['Greenwood', 'Wallumbilla']):
    d.cell(r + 3 + i, 1, st)
    for j, o in enumerate(OUT): d.cell(r + 3 + i, 2 + j, R['drivers'][o]['site'][st] / 100).number_format = PCT
note(d, r + 6, 'Rain since tillage is not in the corrected table, so it is not tested here. Greenmount 10-day rain computed from its daily climate file.')
widths(d, [44, 12, 14, 14, 20])

# ---------------- Cover & roughness
c = wb.create_sheet('Cover & roughness')
c['A1'] = 'Cover and roughness, comparing catchments within the same storm'; c['A1'].font = H1
hdr(c, 3, ['Cover class (%)', 'Total conc., change vs <10%', '95% low', '95% high', 'TSS, change vs <10%', '95% low', '95% high', 'Events (n)'])
for i, (a, t) in enumerate(zip(B['total']['classes'], B['tss']['classes'])):
    rr = 4 + i; c.cell(rr, 1, a['bin'])
    for j, v in enumerate([a['b'], a['lo'], a['hi'], t['b'], t['lo'], t['hi']]):
        c.cell(rr, 2 + j, v / 100).number_format = PCT
    c.cell(rr, 8, a['n'])
hdr(c, 11, ['Measure', 'Total conc.', 'TSS', 'Note'])
c.cell(12, 1, 'Cover coefficient (per % cover), all sites'); c.cell(12, 2, B['total']['coef']); c.cell(12, 3, B['tss']['coef'])
c.cell(12, 4, f"SE {B['total']['se']:.4f} / {B['tss']['se']:.4f}; {B['total']['storms']} storms on 2+ catchments")
for i, st in enumerate(['Greenmount', 'Greenwood', 'Wallumbilla']):
    c.cell(13 + i, 1, f'Cover coefficient, {st}')
    c.cell(13 + i, 2, B['total'][f'cover_{st}'][0]); c.cell(13 + i, 3, B['tss'][f'cover_{st}'][0])
    c.cell(13 + i, 4, f"p = {B['total'][f'cover_{st}'][1]:.3f} / {B['tss'][f'cover_{st}'][1]:.3f}")
c.cell(16, 1, 'Roughness, change per class, all sites'); c.cell(16, 2, B['total']['rough']); c.cell(16, 3, B['tss']['rough'])
c.cell(16, 4, f"p = {B['total']['rough_p']:.2f} / {B['tss']['rough_p']:.2f} (not significant)")
for i, st in enumerate(['Greenmount', 'Greenwood', 'Wallumbilla']):
    c.cell(17 + i, 1, f'Roughness, change per class, {st}')
    c.cell(17 + i, 2, B['total'][f'rough_{st}'][0]); c.cell(17 + i, 3, B['tss'][f'rough_{st}'][0])
    c.cell(17 + i, 4, f"p = {B['total'][f'rough_{st}'][1]:.2f} / {B['tss'][f'rough_{st}'][1]:.2f}")
for rr in range(12, 20):
    c.cell(rr, 2).number_format = c.cell(rr, 3).number_format = ('0.000' if rr < 16 else PCT)
note(c, 21, 'Storm fixed-effect models on log concentration, events with >=1 mm runoff on storms recorded on 2+ catchments; intervals clustered by storm. Roughness models use events with a roughness record.')
widths(c, [44, 16, 12, 44, 16, 10, 10, 10])

# ---------------- Intensity
it = wb.create_sheet('Intensity')
it['A1'] = 'Intensity, Greenwood and Wallumbilla (not available for Greenmount, nor from daily weather)'; it['A1'].font = H1
kk = ['Rain 25 → 50 mm', '10-day rain 20 → 80 mm', 'Cover 5 → 50%', 'Roughness 1 → 3']
r = eff_table(it, 3, R['gwwb_daily'], kk, 'A. Daily conditions only')
r = eff_table(it, r + 1, R['gwwb_I30'], kk + ['I30 15 → 40 mm/h'], 'B. + I30')
r = eff_table(it, r + 1, R['gwwb_peak'], kk + ['Peak runoff 2.5 → 10 mm/h'], 'C. + peak runoff rate (not added to the runoff model)')
it.cell(r + 1, 1, 'D. Observed / predicted soil movement by storm I30 class (load-matched per site, observed runoff)').font = BOLD
hdr(it, r + 2, ['I30 class (mm/h)', 'Storms', 'Observed (t/ha)', 'Predicted, daily', 'Predicted, + I30', 'Obs / pred, daily', 'Obs / pred, + I30'])
for i, row in enumerate(R['i30_classes']):
    rr = r + 3 + i
    for j, v in enumerate([row['cls'], row['storms'], row['obs'], row['pd'], row['pi']]):
        cc = it.cell(rr, 1 + j, v)
        if j >= 2: cc.number_format = '0.0'
    it.cell(rr, 6, f'=C{rr}/D{rr}').number_format = '0.00'; it.cell(rr, 7, f'=C{rr}/E{rr}').number_format = '0.00'
widths(it, [44, 12, 14, 14, 20, 14, 14])

# ---------------- Sites & bedload
sb = wb.create_sheet('Sites & bedload')
sb['A1'] = 'Site differences and bedload'; sb['A1'].font = H1
hdr(sb, 3, ['Site', 'Slope (%)', 'LS', 'Events', 'Median TSS (mg/L)', 'Flow-weighted TSS (mg/L)', 'Flow-weighted total conc. (g/L)',
            'Soil movement total (t/ha)', 'Suspended total (t/ha)', 'Bedload share of load', 'Bedload share, median event', 'Bedload share, events >= 1 t/ha'])
for i, st in enumerate(['Greenmount', 'Greenwood', 'Wallumbilla']):
    x = S[st]; rr = 4 + i
    for j, v in enumerate([st, x['slope'], x['LS'], x['events'], x['tss_median_mg_l'], x['tss_flow_wtd_mg_l'], x['ctot_flow_wtd'], x['SM_total'], x['SS_total']]):
        cc = sb.cell(rr, 1 + j, v)
        if j in (4, 5): cc.number_format = '#,##0'
        if j in (6, 7, 8): cc.number_format = '0.0'
    sb.cell(rr, 10, f'=(H{rr}-I{rr})/H{rr}').number_format = '0%'
    sb.cell(rr, 11, x['bed_share_median_event']).number_format = '0%'
    sb.cell(rr, 12, x['bed_share_events_over_1t']).number_format = '0%'
hdr(sb, 9, ['Site', 'Treatment', 'Mean cover (%)', 'Soil movement (t/ha)', 'Suspended (t/ha)', 'Bedload share', 'Suspended share (delivery ratio)'])
for i, t in enumerate(R['bed_by_treatment']):
    rr = 10 + i
    for j, v in enumerate([t['site'], t['treatment'], t['cover'], t['SM'], t['SS']]):
        cc = sb.cell(rr, 1 + j, v)
        if j >= 2: cc.number_format = '0.0'
    sb.cell(rr, 6, f'=(D{rr}-E{rr})/D{rr}').number_format = '0%'; sb.cell(rr, 7, f'=E{rr}/D{rr}').number_format = '0.00'
rr = 10 + len(R['bed_by_treatment']) + 1
note(sb, rr, 'Bedload = total soil movement - suspended. Totals over each treatment record. Wallumbilla soil movement includes rills and fans only where they were measured, so its bedload is partial.')
note(sb, rr + 1, 'Most Greenwood events are small and nearly all suspended (median event 3% bedload), but the large events are mostly bedload, so 79% of the load is bedload.')
widths(sb, [14, 14, 12, 18, 16, 14, 18, 16, 14, 14, 16, 18])

# ---------------- Load concentration
ev = pd.read_csv(os.path.join(HERE, 'three_site_events.csv'), parse_dates=['date'])
ev = ev[ev.runoff_mm > 0].copy()
ev['SM'] = np.where(ev.suspended_sediment_t_ha.notna(), np.maximum(ev.soil_movement_t_ha, ev.suspended_sediment_t_ha), ev.soil_movement_t_ha)
ev = ev.sort_values('SM', ascending=False)[['site', 'date', 'treatment', 'rain_mm', 'i30_mm_h', 'runoff_mm', 'SM']]
lc = wb.create_sheet('Load concentration')
lc['A1'] = 'How concentrated soil loss is in a few events'; lc['A1'].font = H1
n = len(ev); r0 = 12
hdr(lc, 3, ['Measure', 'Value'])
lc['A4'] = 'Events with runoff and soil movement (n)'; lc['B4'] = f'=COUNT(G{r0 + 1}:G{r0 + n})'
lc['A5'] = 'Largest 10% (n)'; lc['B5'] = '=INT(B4/10)'
lc['A6'] = 'Share of soil movement in the largest 10% of events'; lc['B6'] = f'=SUMPRODUCT(LARGE(G{r0 + 1}:G{r0 + n},ROW(INDIRECT("1:"&B5))))/SUM(G{r0 + 1}:G{r0 + n})'
lc['A7'] = 'Share of runoff in the largest 10% of runoff events'; lc['B7'] = f'=SUMPRODUCT(LARGE(F{r0 + 1}:F{r0 + n},ROW(INDIRECT("1:"&INT(COUNT(F{r0 + 1}:F{r0 + n})/10)))))/SUM(F{r0 + 1}:F{r0 + n})'
lc['A8'] = "Greenwood: share of its soil movement in its 5 largest events"; lc['B8'] = LD['Greenwood']['top5_SM']
lc['A9'] = 'Variance explained by storm identity alone (log soil movement)'; lc['B9'] = R['r2_storm']['np.log(SM)']
for a in ('B6', 'B7', 'B8', 'B9'): lc[a].number_format = '0%' if a != 'B9' else '0.00'
hdr(lc, r0, ['Site', 'Date', 'Treatment', 'Rain (mm)', 'I30 (mm/h)', 'Runoff (mm)', 'Soil movement (t/ha)'])
for i, row in enumerate(ev.itertuples(index=False)):
    for j, v in enumerate(row):
        cc = lc.cell(r0 + 1 + i, 1 + j, v.date() if j == 1 else (None if (isinstance(v, float) and np.isnan(v)) else v))
        if j == 1: cc.number_format = 'yyyy-mm-dd'
widths(lc, [56, 12, 14, 10, 10, 12, 18]); lc.freeze_panes = f'A{r0 + 1}'

# ---------------- Old vs new
ov = wb.create_sheet('Old vs new')
ov['A1'] = 'What changed with the corrected data'; ov['A1'].font = H1
hdr(ov, 3, ['Measure', 'Earlier analysis (Three_sites_clean_data.xlsx, 462 events, undated)', f"Corrected table ({R['n_events']} dated events)", 'Comment'])
rows = [
 ('Greenwood bedload', 'Median event ~4%; total not reliable (suspended mostly 0, soil movement 0 in 48 events)', f"{100*S['Greenwood']['bed_share_load']:.0f}% of load; median event {100*S['Greenwood']['bed_share_median_event']:.0f}%; events >=1 t/ha {100*S['Greenwood']['bed_share_events_over_1t']:.0f}%", 'Resolved: large Greenwood events are mostly bedload'),
 ('Greenmount bedload', '~70% (median event)', f"{100*S['Greenmount']['bed_share_load']:.0f}% of load; median event {100*S['Greenmount']['bed_share_median_event']:.0f}%", 'Confirmed'),
 ('Wallumbilla bedload', 'Near zero', f"{100*S['Wallumbilla']['bed_share_load']:.0f}% of load (partial rill/fan records)", 'Rills and fans now included where measured'),
 ('Cover 5->50%: soil movement / total conc. / TSS', '-78% / -72% / -61%', f"{D['Soil movement']['eff']['Cover 5 → 50%']:.0f}% / {D['Total conc.']['eff']['Cover 5 → 50%']:.0f}% / {D['Suspended conc. (TSS)']['eff']['Cover 5 → 50%']:.0f}%", 'Robust'),
 ('Within-storm cover coefficient, total / TSS', '0.032 / 0.020', f"{B['total']['coef']:.3f} / {B['tss']['coef']:.3f}", 'Robust'),
 ('Roughness 1->3: total conc.', '-39% (significant)', f"{R['drivers_rough']['Total conc.']['eff']['Roughness 1 → 3']:.0f}% (not significant); within storms ~0 at every site", 'Changed: roughness acts on runoff, not concentration'),
 ('Roughness 1->3: runoff', '-32%', f"{R['drivers_rough']['Runoff']['eff']['Roughness 1 → 3']:.0f}%", 'Confirmed'),
 ('Rain 25->50 mm: total conc.', 'no effect', f"+{D['Total conc.']['eff']['Rain 25 → 50 mm']:.0f}% (significant)", 'Changed: acts as an intensity proxy; vanishes with I30 at GW+WB'),
 ('10-day rain 20->80 mm: runoff', '+77%', f"+{D['Runoff']['eff']['10-day rain 20 → 80 mm']:.0f}%", 'Confirmed'),
 ('Rain since tillage', '+37% runoff; no sediment effect', 'not tested', 'Not in the corrected table'),
 ('Median TSS (mg/L): GM / GW / WB', '~2,400 / ~2,600 / ~3,900', f"{S['Greenmount']['tss_median_mg_l']:,.0f} / {S['Greenwood']['tss_median_mg_l']:,.0f} / {S['Wallumbilla']['tss_median_mg_l']:,.0f}", 'Flow-weighted: ' + ' / '.join(f"{S[s]['tss_flow_wtd_mg_l']:,.0f}" for s in ['Greenmount', 'Greenwood', 'Wallumbilla'])),
 ('Largest 10% of events: share of soil movement / runoff', '74% / 41%', f"{100*LD['top10_SM']:.0f}% / {100*LD['top10_Q']:.0f}%", 'Confirmed'),
 ('Daily-data obs/pred, I30 <15 / >40 mm/h', '0.33 / 1.82 (all sites)', ' / '.join(f"{x['ratio_daily']:.2f}" for x in R['i30_classes'] if x['cls'] in ('under 15', 'over 40')) + ' (GW+WB)', 'Confirmed'),
 ('I30 15->40: soil movement', '+105% (all sites)', f"+{R['gwwb_I30']['Soil movement']['eff']['I30 15 → 40 mm/h']:.0f}% (GW+WB)", 'Smaller, still significant'),
 ('Peak runoff 2.5->10: soil movement; R²', '+318%; 0.33 -> 0.60', f"+{R['gwwb_peak']['Soil movement']['eff']['Peak runoff 2.5 → 10 mm/h']:.0f}%; {R['gwwb_daily']['Soil movement']['R2']:.2f} -> {R['gwwb_peak']['Soil movement']['R2']:.2f}", 'Confirmed'),
]
for i, row in enumerate(rows):
    for j, v in enumerate(row):
        cc = ov.cell(4 + i, 1 + j, v); cc.alignment = Alignment(wrap_text=True, vertical='top'); cc.font = BOLD if j == 0 else NORM
    ov.row_dimensions[4 + i].height = 32
widths(ov, [40, 46, 46, 44])

# ---------------- Caveats
cv = wb.create_sheet('Caveats')
cv['A1'] = 'Caveats and data handling'; cv['A1'].font = H1
for i, t in enumerate([
    'Source: three_site_events.csv (compiled 8 Nov 2026; Greenwood from Greenwood_events_clean.csv, Wallumbilla from Wallumbilla_events_clean.xlsx, Greenmount from the data package with corrections).',
    'Greenmount events run to 1991, beyond the April 1989 model period; Wallumbilla includes a pasture bay (16 events).',
    'Greenmount has no I30, peak runoff or Burnt roughness records; intensity results are for Greenwood and Wallumbilla only, and roughness results exclude Greenmount Burnt.',
    'Greenmount 10-day prior rain computed from its daily climate file (sum of the 10 days before the rain day).',
    'Rain since tillage is not in the corrected table and was not tested.',
    'Total soil movement taken as at least the suspended load (22 Greenwood events had soil movement a few kg/ha below suspended, from rounding).',
    'Wallumbilla soil movement = suspended + rills + fans where measured, otherwise suspended only, so its bedload share is a lower bound.',
    'Bootstrap intervals resample whole storms (300 resamples; 200 for the Greenwood + Wallumbilla intensity models).']):
    cc = cv.cell(3 + i, 1, t); cc.font = NORM; cc.alignment = Alignment(wrap_text=True, vertical='top'); cv.row_dimensions[3 + i].height = 30
widths(cv, [130])

wb.save(os.path.join(HERE, 'event_statistics_summary_corrected.xlsx'))
print('saved')
