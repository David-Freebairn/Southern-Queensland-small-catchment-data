"""Put corrected Greenwood event sediment loads onto the package's daily (9 am - 9 am) rows.

Daily rain and runoff in greenwood/events_runoff_sediment.csv are kept as they are.
Each corrected event (storm day d, from three_site_events.csv) is matched to the
package days d .. d+3 for the same treatment; a package day goes to the event whose
offset is closest to the usual +1 day. The event's soil movement and suspended load
are spread over its package days in proportion to daily runoff (all on the
d+1 row if those days have no runoff). sediment_conc_g_l = suspended / runoff x 100,
as before.

Usage: python gw_daily_from_events.py <package dir> <three_site_events.csv> <out.csv>
"""
import sys
import pandas as pd

pkg, evf, out = sys.argv[1:4]
g = pd.read_csv(f'{pkg}/greenwood/events_runoff_sediment.csv', parse_dates=['date'])
e = pd.read_csv(evf, parse_dates=['date'])
e = e[e.site == 'Greenwood'].reset_index(drop=True)

g['event'] = -1
for i, row in g.iterrows():
    c = e[(e.treatment == row.treatment)]
    off = (row.date - c.date).dt.days
    c = c[(off >= 0) & (off <= 3)]
    if len(c):
        k = (((row.date - c.date).dt.days - 1).abs()).idxmin()
        g.at[i, 'event'] = k

new = g.copy()
new['soil_movement_t_ha'] = 0.0
new['suspended_sediment_t_ha'] = 0.0
added = []
for k, ev in e.iterrows():
    rows = new.index[new.event == k]
    if len(rows) == 0:
        if ev.soil_movement_t_ha > 0 or ev.suspended_sediment_t_ha > 0 or ev.runoff_mm > 0:
            added.append(ev)
        continue
    q = new.loc[rows, 'runoff_mm'].fillna(0)
    w = q / q.sum() if q.sum() > 0 else pd.Series(1.0 / len(rows), index=rows)
    sm = max(ev.soil_movement_t_ha, ev.suspended_sediment_t_ha)
    new.loc[rows, 'soil_movement_t_ha'] = (sm * w).round(4)
    new.loc[rows, 'suspended_sediment_t_ha'] = (ev.suspended_sediment_t_ha * w).round(5)

# package days with no corrected event keep their original loads, except zero-runoff
# days (rill survey dates, e.g. Burnt 10 Dec 1980), whose loads are now in the event
keep = (new.event == -1) & (new.runoff_mm.fillna(0) > 0)
new.loc[keep, ['soil_movement_t_ha', 'suspended_sediment_t_ha']] = g.loc[keep, ['soil_movement_t_ha', 'suspended_sediment_t_ha']]
new['sediment_conc_g_l'] = (new.suspended_sediment_t_ha / new.runoff_mm * 100).where(new.runoff_mm > 0, 0).round(3)
new.drop(columns='event')[g.columns.drop('event')].to_csv(out, index=False, date_format='%Y-%m-%d')

print('package days matched to a corrected event:', (g.event >= 0).sum(), 'of', len(g))
print('package days with load but no corrected event:', int(((g.event < 0) & (g.soil_movement_t_ha > 0)).sum()))
print('corrected events with load or runoff but no package day:', len(added))
for a in added:
    print('  ', a.date.date(), a.treatment, a.runoff_mm, a.soil_movement_t_ha, a.suspended_sediment_t_ha)
