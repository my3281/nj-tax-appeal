"""v2 data prep: houses (v2 + coords + TY2026 MOD-IV assessment/tax) and comps (SR1A library + coords)."""
import pandas as pd, numpy as np, json
import os
from counties import ACTIVE, EXCLUDE, modiv_file, parcel_file
UP = os.environ.get('NJ_DATA', '../raw/')
def nk_v2(x):
    x = (x or '').ljust(9); base = x[:5].strip().lstrip('0') or '0'; suf = x[5:].strip().lstrip('0')
    return base + ('.' + suf if suf else '')
def nk_c(x):
    x = str(x or '').strip()
    if '.' in x:
        b, s = x.split('.', 1); b = b.lstrip('0') or '0'; s = s.strip().lstrip('0'); return b + ('.' + s if s else '')
    return x.lstrip('0') or '0'
num = lambda s: int(s.strip()) if s.strip().isdigit() else None

v = pd.read_csv('nj_sf_homes.csv', dtype=str)
v = v[~v['COUNTY-DISTRICT'].isin(EXCLUDE)].copy()                       # South Plainfield excluded
v['key'] = list(zip(v['COUNTY-DISTRICT'], v['BLOCK'].fillna('').map(nk_v2), v['LOT'].fillna('').map(nk_v2)))
v['qual_k'] = v['QUALIFIER'].fillna('').str.strip()
v['ambiguous'] = v.key.duplicated(keep=False)
print('v2 houses excl. South Plainfield', len(v), '| ambiguous block/lot rows', int(v.ambiguous.sum()))

# 1) coordinates from NJOGIS parcels (location only, not a valuation feature)
c = pd.concat([pd.read_csv(UP + parcel_file(k), dtype=str, usecols=['PCL_MUN', 'PCLBLOCK', 'PCLLOT', 'LAT', 'LON'])
               for k in ACTIVE])
c = c[c.LAT.notna()]
c['key'] = list(zip(c.PCL_MUN, c.PCLBLOCK.map(nk_c), c.PCLLOT.map(nk_c)))
c[['LAT', 'LON']] = c[['LAT', 'LON']].astype(float)
c = c.groupby('key')[['LAT', 'LON']].mean()                 # several parcel rows for one block/lot: mean position
v = v.join(c[['LAT', 'LON']], on='key')
print('coords matched', int(v.LAT.notna().sum()), f'{v.LAT.notna().mean()*100:.1f}%')

# 2) TY2026 MOD-IV: assessment, last-year (2025) tax, prior-year (TY2025) assessment; keyed incl. qualifier
recs = {}
for f in map(modiv_file, ACTIVE):
    for L in open(UP + f, encoding='latin-1'):
        if L[55:58].strip() != '2': continue
        k = (L[0:4], nk_v2(L[4:13]), nk_v2(L[13:22]), L[22:33].strip())
        t = L[600:609].strip()
        recs[k] = (num(L[420:429]), num(L[429:438]), num(L[438:447]), (int(t) / 100 if t.isdigit() else None), num(L[682:691]))
vals = [recs.get((k[0], k[1], k[2], q)) for k, q in zip(v.key, v.qual_k)]
for i, col in enumerate(['land26', 'impr26', 'net26', 'tax25', 'net25']):
    v[col] = [x[i] if x else None for x in vals]
print('MOD-IV matched', int(v.net26.notna().sum()), '| net26>0', int((v.net26 > 0).sum()), '| tax25>0', int((v.tax25 > 0).sum()))

# 3) Municipal parameters (municipal_2026.csv): TY2026 Chapter 123 ratios, 2024/2025 general and effective rates, and whether
#    the town is on the state's list of approved 2026 revaluations and reassessments. That list, not the size of the change
#    in assessments, decides which towns are held to 100% of market value.
T = pd.read_csv('municipal_2026.csv', dtype={'code': str}).set_index('code')
mun = []
for (code, name), g in v.groupby(['COUNTY-DISTRICT', 'MUNICIPALITY']):
    t = T.loc[code]
    ok = g.net26.gt(0) & g.net25.gt(0)
    chg = float((g.net26[ok] / g.net25[ok]).median()) if ok.any() else None
    s26, s25 = g.net26[ok].sum(), g.net25[ok].sum()
    reval = bool(t.reval26)
    rate26 = t.g25 * s25 / s26 if reval and s26 > 0 else t.g25              # levy-neutral rescale in revaluation towns
    if not reval and chg is not None and not 0.87 <= chg <= 1.15: print('CHECK: assessments moved but not on the state list:', code, name, round(chg, 3))
    mun.append(dict(code=code, name=name, county=t.county, ch123=(t.ch123_avg, t.ch123_lo, t.ch123_hi), g25=t.g25, e25=t.e25,
                    reval26=reval, assess_change=round(chg, 3) if chg else None, g26_est=round(rate26, 4), n=len(g)))
M = pd.DataFrame(mun)
print('munis', len(M))
print('revaluation/reassessment in TY2026 (state list):')
print(M[M.reval26][['name', 'assess_change', 'g25', 'g26_est']].to_string())
M.to_json('munis_v2.json', orient='records', force_ascii=False, indent=1)
v.drop(columns=['key']).to_pickle('houses_v2.pkl')
