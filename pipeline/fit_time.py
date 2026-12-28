"""Time adjustment: one straight-line trend per county and property type, replacing the municipal time trends.

Run after types/augment.py (it rewrites ../docs/data/meta.json). Only the time coefficients change; every other rate stays.

For each county and property type, a robust (Huber) log-price regression on the usable sales in the comp window
(10/1/2024-9/30/2025) gives one slope per month:
    ln(price) = months + ln(living area) + ln(lot) + age + building class + stories + garage spaces
                + missing-value indicators + municipality fixed effects
A two-, three- or four-family type with fewer than MIN_N sales uses its county's pooled two- to four-family slope,
fitted the same way on all those sales together with an indicator for each unit count.
If the county has fewer than MIN_N two- to four-family sales in all, or fewer than MIN_N condo sales, the slope of all covered
counties together is used for that type. Townhouses with fewer than MIN_N sales use their county's single-family slope.
Writes time_slopes.csv and sets months = slope and months_h1..3 = 0 in every municipality's rates.
"""
import json, numpy as np, pandas as pd, statsmodels.api as sm
from counties import NAME as COUNTY

DATA = '../docs/data/'
WIN = ('2024-10-01', '2025-09-30'); REF = pd.Timestamp('2025-10-01')
MIN_N = 100
TYPES = {'1': 'Single-family', '2': 'Two-family', '3': 'Three-family', '4': 'Four-family', 'T': 'Townhouse / semi-detached', 'C': 'Condo'}
COLS = ['block', 'lotno', 'addr', 'date', 'price', 'sqft', 'lot', 'yb', 'cls', 'stories', 'gar', 'lat', 'lon', 'net26', 'tax25', 'type', 'qual', 'nu']

meta = json.load(open(DATA + 'meta.json'))
rows = []
for code in meta['munis']:
    for r in json.load(open(f'{DATA}m{code}.json'))['c']:
        d = dict(zip(COLS, r)); d['muni'] = code; rows.append(d)
d = pd.DataFrame(rows)
d['type'] = d['type'].fillna('1'); d['date'] = pd.to_datetime(d['date'])
d = d[(d.date >= WIN[0]) & (d.date <= WIN[1]) & (d.price >= 75000) & (d.sqft > 0)].copy()
d['months'] = (d.date - REF).dt.days / 30.44
d['county'] = d.muni.str[:2].map(COUNTY)

def design(g, units=False):
    Z = pd.DataFrame(index=g.index)
    Z['months'] = g.months; Z['ln_sqft'] = np.log(g.sqft)
    lot = g.lot.where(g.lot > 0); Z['lot_na'] = lot.isna().astype(float); Z['ln_lot'] = np.log(lot).fillna(0)
    yb = g.yb.where(g.yb > 1800); Z['yb_na'] = yb.isna().astype(float); Z['age'] = (2025 - yb).fillna(0)
    c = g.cls.where(((g.cls >= 12) & (g.cls <= 25)) | (g.type == 'T')); Z['cls_na'] = c.isna().astype(float); Z['cls'] = c.fillna(0)
    Z['sty_na'] = g.stories.isna().astype(float); Z['sty'] = g.stories.fillna(0).clip(0, 3)
    Z['gar_na'] = g.gar.isna().astype(float); Z['gar'] = g.gar.fillna(0).clip(0, 4)
    if units: Z['units3'] = (g.type == '3').astype(float); Z['units4'] = (g.type == '4').astype(float)
    Z = pd.concat([Z, pd.get_dummies(g.muni, drop_first=True, dtype=float)], axis=1)
    Z = Z.loc[:, (Z.std() > 0) | (Z.columns == 'months')]
    return sm.add_constant(Z, has_constant='add')

def slope(g, units=False):
    Z = design(g, units)
    if len(g) < Z.shape[1] + 5: return None, None
    f = sm.RLM(np.log(g.price), Z, M=sm.robust.norms.HuberT()).fit()
    return float(f.params['months']), float(f.bse['months'])

state24 = slope(d[d.type.isin(['2', '3', '4'])], units=True)      # all covered counties together, for counties with few sales
stateC = slope(d[d.type == 'C'])
out, S = [], {}
for cty in COUNTY.values():
    g24 = d[(d.county == cty) & d.type.isin(['2', '3', '4'])]
    small24 = len(g24) < MIN_N
    pooled = state24 if small24 else slope(g24, units=True)
    single = slope(d[(d.county == cty) & (d.type == '1')])
    for t in TYPES:
        g = d[(d.county == cty) & (d.type == t)]
        own = t == '1' or len(g) >= MIN_N
        b, se = slope(g) if own else single if t == 'T' else stateC if t == 'C' else pooled
        src = 'own' if own else 'county single-family' if t == 'T' else 'all counties, condo' if t == 'C' else 'all counties, two- to four-family' if small24 else f'pooled two- to four-family ({len(g24)} sales)'
        S[(cty, t)] = b
        out.append(dict(county=cty, type=TYPES[t], sales=len(g), slope_per_month=round(b, 5), se=round(se, 5),
                        per_year=f'{100 * (np.exp(12 * b) - 1):+.1f}%', source=src))
pd.DataFrame(out).to_csv('time_slopes.csv', index=False)
print(pd.DataFrame(out).to_string(index=False))

def linear(b, s):
    b['months'] = s
    for k in list(b):
        if k.startswith('months_h'): b[k] = 0.0
for m in meta['munis'].values():
    linear(m['b'], S[(m['county'], '1')])
    for t, b in (m.get('bt') or {}).items(): linear(b, S[(m['county'], t)])
    if m.get('signfix'): m['signfix'] = ','.join(x for x in m['signfix'].split(',') if x and x != 'time→county')
json.dump(meta, open(DATA + 'meta.json', 'w'), ensure_ascii=False, indent=1)
print('time trend set for', len(meta['munis']), 'municipalities')
