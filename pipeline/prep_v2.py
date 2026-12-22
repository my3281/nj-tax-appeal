"""v2 data prep: houses (v2 + coords + TY2026 MOD-IV assessment/tax) and comps (SR1A library + coords)."""
import pandas as pd, numpy as np, json
import os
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

v = pd.read_csv(UP + 'nj_sf_homes_21fields_v2.csv', dtype=str)
v = v[v['COUNTY-DISTRICT'] != '1222'].copy()                       # South Plainfield excluded
v['key'] = list(zip(v['COUNTY-DISTRICT'], v['BLOCK'].fillna('').map(nk_v2), v['LOT'].fillna('').map(nk_v2)))
v['qual_k'] = v['QUALIFIER'].fillna('').str.strip()
v['ambiguous'] = v.key.duplicated(keep=False)
print('v2 houses excl. South Plainfield', len(v), '| ambiguous block/lot rows', int(v.ambiguous.sum()))

# 1) coordinates from NJOGIS parcels (location only, not a valuation feature)
c = pd.concat([pd.read_csv(UP + f'nj_c2_{k}.csv', dtype=str, usecols=['PCL_MUN', 'PCLBLOCK', 'PCLLOT', 'LAT', 'LON'])
               for k in ['bergen', 'essex', 'middlesex']])
c = c[c.LAT.notna()]
c['key'] = list(zip(c.PCL_MUN, c.PCLBLOCK.map(nk_c), c.PCLLOT.map(nk_c)))
c[['LAT', 'LON']] = c[['LAT', 'LON']].astype(float)
c = c.groupby('key')[['LAT', 'LON']].mean()                 # several parcel rows for one block/lot: mean position
v = v.join(c[['LAT', 'LON']], on='key')
print('coords matched', int(v.LAT.notna().sum()), f'{v.LAT.notna().mean()*100:.1f}%')

# 2) TY2026 MOD-IV: assessment, last-year (2025) tax, prior-year (TY2025) assessment; keyed incl. qualifier
recs = {}
for f in ['Bergen 26 RE.txt', 'Essex 26 RE.txt', 'Middlesex 26 RE.txt']:
    for L in open(UP + f, encoding='latin-1'):
        if L[55:58].strip() != '2': continue
        k = (L[0:4], nk_v2(L[4:13]), nk_v2(L[13:22]), L[22:33].strip())
        t = L[600:609].strip()
        recs[k] = (num(L[420:429]), num(L[429:438]), num(L[438:447]), (int(t) / 100 if t.isdigit() else None), num(L[682:691]))
vals = [recs.get((k[0], k[1], k[2], q)) for k, q in zip(v.key, v.qual_k)]
for i, col in enumerate(['land26', 'impr26', 'net26', 'tax25', 'net25']):
    v[col] = [x[i] if x else None for x in vals]
print('MOD-IV matched', int(v.net26.notna().sum()), '| net26>0', int((v.net26 > 0).sum()), '| tax25>0', int((v.tax25 > 0).sum()))

# 3) Municipal parameters: TY2026 Chapter 123 ratios (2026CH123.pdf) and 2025 general rates; revaluation detection
ch = {}
for L in open('ch123_2026.psv'):
    cty, name, avg, lo, hi = L.strip().split('|'); ch[name.replace('**', '').strip()] = (float(avg), float(lo), float(hi))
r25 = {}
for L in open('rates_2024_2025.psv'):
    p = L.strip().split('|'); r25[p[1]] = (float(p[4]), float(p[5]))       # 2025 general, effective
ALIAS = {'Fair Lawn Boro': 'FAIRLAWN BORO', 'Ho-Ho-Kus Boro': 'HOHOKUS BORO', 'Hasbrouck Heights Boro': 'HASBROUCK HGHTS BORO',
         'East Rutherford Boro': 'E RUTHERFORD BORO', 'South Hackensack Twp': 'SO HACKENSACK TWP', 'Upper Saddle River Boro': 'UPPER SADDLE RIV BORO',
         'River Edge Boro': 'RIVEREDGE BORO', 'River Vale Twp': 'RIVERVALE TWP', 'Wood-Ridge Boro': 'WOOD RIDGE BORO', 'Caldwell Boro': 'CALDWELL BORO TWP',
         'Orange City': 'ORANGE CITY TWP', 'South Orange Village': 'SOUTH ORANGE VILLAGE TWP', 'City Of Orange Twp': 'ORANGE CITY TWP', 'City of Orange Twp': 'ORANGE CITY TWP',
         'Essex Fells Boro': 'ESSEX FELLS TWP', 'Glen Ridge Boro': 'GLEN RIDGE TWP', 'North Caldwell Boro': 'NORTH CALDWELL TWP'}
mun = []
for (code, name), g in v.groupby(['COUNTY-DISTRICT', 'MUNICIPALITY']):
    key = ALIAS.get(name, name.upper().replace('.', ''))
    a = ch.get(key); r = r25.get(key)
    ok = g.net26.gt(0) & g.net25.gt(0)
    chg = float((g.net26[ok] / g.net25[ok]).median()) if ok.any() else None
    s26, s25 = g.net26[ok].sum(), g.net25[ok].sum()
    reval = chg is not None and (chg > 1.15 or chg < 0.87)
    rate26 = r[0] * s25 / s26 if (r and reval) else (r[0] if r else None)   # levy-neutral rescale in revaluation towns
    mun.append(dict(code=code, name=name, county=g['COUNTY'].iloc[0], key=key, ch123=a, g25=r[0] if r else None, e25=r[1] if r else None,
                    reval26=reval, assess_change=round(chg, 3) if chg else None, g26_est=round(rate26, 4) if rate26 else None, n=len(g)))
M = pd.DataFrame(mun)
print('munis', len(M), '| missing ch123', M.ch123.isna().sum(), list(M[M.ch123.isna()].name), '| missing rate', M.g25.isna().sum(), list(M[M.g25.isna()].name))
print('revaluation/reassessment in TY2026 (median TY26/TY25 assessment change outside 0.87–1.15):')
print(M[M.reval26][['name', 'assess_change', 'g25', 'g26_est']].to_string())
M.to_json('munis_v2.json', orient='records', force_ascii=False, indent=1)
v.drop(columns=['key']).to_pickle('houses_v2.pkl')
